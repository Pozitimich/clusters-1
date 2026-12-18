# services/turn_service.py
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from domain.battle import resolve_battle
from domain.game_rules import GameRules
from domain.models import (
    Action,
    BattleAction,
    BuildBuildingAction,
    Building,
    BuildingType,
    CancelConstructionAction,
    ConstructionSite,
    GameMap,
    MoveUnitAction,
    ProduceUnitAction,
    Session,
    SessionStatus,
    Unit,
    UnitType,
)
from domain.resource_ledger import action_cost, compute_income
from domain.validation_rules import (
    _build_route,
    check_battle,
    check_build_building,
    check_cancel_construction,
    check_move_unit,
    check_produce_unit,
    owners_on_location,
)
from infrastructure.file_lock import exclusive_lock
from infrastructure.repositories import (
    LogRepository,
    MapRepository,
    OrdersRepository,
    StateRepository,
)
from infrastructure.serialization import (
    building_from_dict,
    building_to_dict,
    map_from_dict,
    map_to_dict,
    unit_from_dict,
    unit_to_dict,
)
from services.scoring_service import ScoringService
from services.session_service import SessionService


@dataclass
class _State:
    buildings: dict[str, Building]
    units: dict[str, Unit]
    construction_sites: dict[str, ConstructionSite]


class TurnService:
    def __init__(self, session_service: SessionService, sessions_root: Path):
        self.session_service = session_service
        self.sessions_root = sessions_root
        self.scoring_service = ScoringService(sessions_root)

    def _lock_path(self, session_id: str) -> Path:
        return self.sessions_root / session_id / ".lock"

    def _load_state(self, session_id: str, turn: int) -> _State:
        d = self.sessions_root / session_id
        raw = StateRepository(d).load_snapshot(turn) or {}
        buildings = {
            bid: building_from_dict(x)
            for bid, x in raw.get("buildings", {}).items()
        }
        units = {uid: unit_from_dict(x) for uid, x in raw.get("units", {}).items()}
        sites = {
            sid: ConstructionSite(**x)
            for sid, x in raw.get("construction_sites", {}).items()
        }
        return _State(buildings=buildings, units=units, construction_sites=sites)

    def _save_state(self, session_id: str, turn: int, state: _State) -> None:
        d = self.sessions_root / session_id
        snapshot = {
            "buildings": {bid: building_to_dict(b) for bid, b in state.buildings.items()},
            "units": {uid: unit_to_dict(u) for uid, u in state.units.items()},
            "construction_sites": {
                sid: {
                    "id": cs.id,
                    "owner": cs.owner,
                    "target_kind": cs.target_kind,
                    "type_name": cs.type_name,
                    "location_id": cs.location_id,
                    "turns_left": cs.turns_left,
                    "started_turn": cs.started_turn,
                }
                for sid, cs in state.construction_sites.items()
            },
        }
        StateRepository(d).save_snapshot(turn, snapshot)

    def _all_submitted(self, session: Session) -> bool:
        d = self.sessions_root / session.id
        submitted = set(OrdersRepository(d).list_drafts(session.turn))
        players = set(session.players.keys())
        return players.issubset(submitted)

    def try_auto_turn(self, session_id: str) -> Session:
        with exclusive_lock(self._lock_path(session_id)):
            session = self.session_service.load_session(session_id)
            if session.status is not SessionStatus.ACTIVE:
                return session
            if not self._all_submitted(session):
                return session
            return self._run_turn_locked(session)

    def run_turn(self, session_id: str) -> Session:
        with exclusive_lock(self._lock_path(session_id)):
            session = self.session_service.load_session(session_id)
            return self._run_turn_locked(session)

    def _run_turn_locked(self, session: Session) -> Session:
        session_id = session.id
        if session.status is not SessionStatus.ACTIVE:
            return session
        limit = session.config.session_turns
        if limit is not None and session.turn >= limit:
            self._finalize(session)
            return session

        d = self.sessions_root / session_id
        game_map: GameMap = map_from_dict(MapRepository(d).load_raw())
        state = self._load_state(session_id, session.turn)
        log_repo = LogRepository(d)
        orders_repo = OrdersRepository(d)

        drafts: dict[str, list[Action]] = {}
        for login in session.players:
            raw = orders_repo.load_draft(session.turn, login)
            drafts[login] = self._actions_from_raw(raw or [])

        self._income_phase(session, state, game_map)
        self._construction_phase(session, state, game_map, drafts, log_repo)
        self._unit_production_phase(session, state, game_map, drafts, log_repo)
        self._movement_phase(session, state, game_map, drafts, log_repo)
        self._battle_phase(session, state, game_map, drafts, log_repo)

        MapRepository(d).save_raw(map_to_dict(game_map))

        session.turn += 1
        self._save_state(session_id, session.turn, state)
        self.session_service.save_session(session)

        log_repo.append(
            session.turn,
            {
                "turn": session.turn - 1,
                "level": "info",
                "player_login": None,
                "message": f"turn {session.turn - 1} resolved",
                "action": None,
            },
        )

        if limit is not None and session.turn > limit:
            self._finalize(session)

        return session

    def _finalize(self, session: Session) -> None:
        report = self.scoring_service.score(session)
        self.scoring_service.save_report(session, report)
        session.status = SessionStatus.FINISHED
        self.session_service.save_session(session)

    # ---------- Фазы ----------

    def _income_phase(self, session, state, game_map):
        for login, player in session.players.items():
            income_m, income_c = compute_income(
                login, list(state.buildings.values()), game_map
            )
            player.metal += income_m
            player.crystals += income_c

    def _advance_building_sites(self, state: _State) -> None:
        finished: list[str] = []
        for sid, cs in list(state.construction_sites.items()):
            if cs.target_kind != "building":
                continue
            cs.turns_left -= 1
            if cs.turns_left <= 0:
                finished.append(sid)
        for sid in finished:
            cs = state.construction_sites.pop(sid)
            new_id = self._next_id("bld", state.buildings)
            state.buildings[new_id] = Building(
                id=new_id,
                type=BuildingType(cs.type_name),
                owner=cs.owner,
                location_id=cs.location_id,
            )
            if cs.type_name == "city":
                for bid, b in list(state.buildings.items()):
                    if (
                        b.location_id == cs.location_id
                        and b.owner == cs.owner
                        and b.type is BuildingType.LOGISTICS_HUB
                    ):
                        state.buildings.pop(bid, None)
                for s_id, s in list(state.construction_sites.items()):
                    if (
                        s.location_id == cs.location_id
                        and s.owner == cs.owner
                        and s.target_kind == "building"
                        and s.type_name == "logistics_hub"
                    ):
                        state.construction_sites.pop(s_id, None)

    def _construction_phase(self, session, state, game_map, drafts, log_repo):
        for login in sorted(session.players, key=lambda l: session.players[l].letter):
            for action in drafts.get(login, []):
                if isinstance(action, BuildBuildingAction):
                    reason = check_build_building(
                        login, action, game_map,
                        list(state.buildings.values()),
                        list(state.units.values()),
                    )
                    if reason is not None:
                        self._log_rejected(log_repo, session, login, action, reason)
                        continue
                    player = session.players[login]
                    cost_m, cost_c = action_cost(action)
                    if action.building_type is BuildingType.CITY:
                        has_hub = any(
                            b.location_id == action.location_id
                            and b.owner == login
                            and b.type is BuildingType.LOGISTICS_HUB
                            for b in state.buildings.values()
                        ) or any(
                            cs.location_id == action.location_id
                            and cs.owner == login
                            and cs.target_kind == "building"
                            and cs.type_name == "logistics_hub"
                            for cs in state.construction_sites.values()
                        )
                        if has_hub:
                            cost_m = max(0, cost_m - GameRules.COST_METAL["logistics_hub"])
                            cost_c = max(0, cost_c - GameRules.COST_CRYSTALS["logistics_hub"])
                    if player.metal < cost_m or player.crystals < cost_c:
                        self._log_rejected(
                            log_repo, session, login, action, "insufficient resources"
                        )
                        continue
                    player.metal -= cost_m
                    player.crystals -= cost_c
                    site_id = self._next_id("cs", state.construction_sites)
                    state.construction_sites[site_id] = ConstructionSite(
                        id=site_id,
                        owner=login,
                        target_kind="building",
                        type_name=action.building_type.value,
                        location_id=action.location_id,
                        turns_left=GameRules.BUILD_TURNS[action.building_type.value],
                        started_turn=session.turn,
                    )
                elif isinstance(action, CancelConstructionAction):
                    reason = check_cancel_construction(
                        login, action,
                        list(state.construction_sites.values()),
                        session.turn,
                    )
                    if reason is not None:
                        self._log_rejected(log_repo, session, login, action, reason)
                        continue
                    cs = state.construction_sites.pop(action.construction_site_id)
                    player = session.players[login]
                    player.metal += GameRules.COST_METAL.get(cs.type_name, 0)
                    player.crystals += GameRules.COST_CRYSTALS.get(cs.type_name, 0)
        self._advance_building_sites(state)

    def _unit_production_phase(self, session, state, game_map, drafts, log_repo):
        for login in sorted(session.players, key=lambda l: session.players[l].letter):
            for action in drafts.get(login, []):
                if not isinstance(action, ProduceUnitAction):
                    continue
                reason = check_produce_unit(
                    login, action, game_map,
                    list(state.buildings.values()),
                    list(state.construction_sites.values()),
                )
                if reason is not None:
                    self._log_rejected(log_repo, session, login, action, reason)
                    continue
                player = session.players[login]
                cost_m, cost_c = action_cost(action)
                if player.metal < cost_m or player.crystals < cost_c:
                    self._log_rejected(
                        log_repo, session, login, action, "insufficient resources"
                    )
                    continue
                player.metal -= cost_m
                player.crystals -= cost_c
                site_id = self._next_id("cs", state.construction_sites)
                state.construction_sites[site_id] = ConstructionSite(
                    id=site_id,
                    owner=login,
                    target_kind="unit",
                    type_name=action.unit_type.value,
                    location_id=action.location_id,
                    turns_left=GameRules.BUILD_TURNS[action.unit_type.value],
                    started_turn=session.turn,
                )
        finished: list[str] = []
        for sid, cs in list(state.construction_sites.items()):
            if cs.target_kind != "unit":
                continue
            cs.turns_left -= 1
            if cs.turns_left <= 0:
                finished.append(sid)
        for sid in finished:
            cs = state.construction_sites.pop(sid)
            new_id = self._next_id("unit", state.units)
            state.units[new_id] = Unit(
                id=new_id,
                type=UnitType(cs.type_name),
                owner=cs.owner,
                location_id=cs.location_id,
            )

    def _movement_phase(self, session, state, game_map, drafts, log_repo):
        moved_units: set[str] = set()
        for login in sorted(session.players, key=lambda l: session.players[l].letter):
            for action in drafts.get(login, []):
                if not isinstance(action, MoveUnitAction):
                    continue
                reason = check_move_unit(
                    login, action, game_map,
                    list(state.units.values()), moved_units,
                )
                if reason is not None:
                    self._log_rejected(log_repo, session, login, action, reason)
                    continue
                unit = state.units.get(action.unit_id)
                if unit is None:
                    self._log_rejected(log_repo, session, login, action, "unit disappeared")
                    continue
                source = game_map.locations.get(unit.location_id)
                target = game_map.locations.get(action.target_location_id)
                if source and target:
                    dist = ((source.x - target.x) ** 2 + (source.y - target.y) ** 2) ** 0.5
                    if dist <= GameRules.SCOUT_RANGE:
                        unit.location_id = action.target_location_id
                        unit.route = []
                    else:
                        unit.route = _build_route(
                            unit.location_id, action.target_location_id, game_map
                        )
                moved_units.add(unit.id)

        for unit in state.units.values():
            if not unit.route:
                continue
            next_loc = unit.route.pop(0)
            unit.location_id = next_loc

    def _battle_phase(self, session, state, game_map, drafts, log_repo):
        battles: list[tuple[str, str, str | None]] = []
        for login in sorted(session.players, key=lambda l: session.players[l].letter):
            for action in drafts.get(login, []):
                if not isinstance(action, BattleAction):
                    continue
                reason = check_battle(
                    login, action, game_map,
                    list(state.buildings.values()),
                    list(state.units.values()),
                )
                if reason is not None:
                    self._log_rejected(log_repo, session, login, action, reason)
                    continue
                battles.append((action.location_id, login, action.target_login))

        for location_id, attacker, target in battles:
            owners = owners_on_location(
                location_id,
                list(state.buildings.values()),
                list(state.units.values()),
            )
            enemies = [o for o in owners if o != attacker]
            neutral_buildings = [
                b for b in state.buildings.values()
                if b.location_id == location_id and b.owner is None
            ]
            if target is None:
                if len(enemies) == 1:
                    target_login = enemies[0]
                elif len(enemies) == 0 and neutral_buildings:
                    for b in neutral_buildings:
                        b.owner = attacker
                    log_repo.append(
                        session.turn,
                        {
                            "turn": session.turn,
                            "level": "info",
                            "player_login": attacker,
                            "message": f"captured neutral buildings at {location_id}",
                            "action": {"kind": "battle", "location_id": location_id},
                        },
                    )
                    continue
                else:
                    continue
            else:
                target_login = target

            result = resolve_battle(
                attacker, target_login, location_id,
                list(state.buildings.values()),
                list(state.units.values()),
            )
            for uid in result.destroyed_units:
                state.units.pop(uid, None)
            for bid, new_owner in result.buildings_to_new_owner.items():
                if bid in state.buildings:
                    state.buildings[bid].owner = new_owner
            log_repo.append(
                session.turn,
                {
                    "turn": session.turn,
                    "level": "info",
                    "player_login": None,
                    "message": f"battle at {location_id}: {attacker} vs {target_login}, winner={result.winner}",
                    "action": {"kind": "battle", "location_id": location_id},
                },
            )

        self._recompute_location_owners(state, game_map)
        self._remove_players_without_shipyard(session, state, log_repo)

    def _recompute_location_owners(self, state: _State, game_map: GameMap) -> None:
        for loc in game_map.locations.values():
            city_or_ship = next(
                (
                    b for b in state.buildings.values()
                    if b.location_id == loc.id
                    and b.type in (BuildingType.CITY, BuildingType.SHIPYARD)
                ),
                None,
            )
            loc.owner = city_or_ship.owner if city_or_ship is not None else None

    def _remove_players_without_shipyard(self, session, state, log_repo):
        for login in list(session.players.keys()):
            has_shipyard = any(
                b.owner == login and b.type is BuildingType.SHIPYARD
                for b in state.buildings.values()
            )
            if has_shipyard:
                continue
            for uid in [u.id for u in state.units.values() if u.owner == login]:
                state.units.pop(uid, None)
            for b in state.buildings.values():
                if b.owner == login:
                    b.owner = None
            session.players.pop(login, None)
            log_repo.append(
                session.turn,
                {
                    "turn": session.turn,
                    "level": "info",
                    "player_login": login,
                    "message": "player removed: no shipyard left",
                    "action": None,
                },
            )

    def _log_rejected(self, log_repo, session, login, action, reason):
        log_repo.append(
            session.turn,
            {
                "turn": session.turn,
                "level": "warning",
                "player_login": login,
                "message": f"action rejected: {reason}",
                "action": {"kind": getattr(action, "kind", "unknown")},
            },
        )

    @staticmethod
    def _next_id(prefix: str, store: dict) -> str:
        i = 1
        while f"{prefix}_{i:03d}" in store:
            i += 1
        return f"{prefix}_{i:03d}"

    @staticmethod
    def _actions_from_raw(raw: list[dict]) -> list[Action]:
        result: list[Action] = []
        for d in raw:
            kind = d.get("kind")
            if kind == "build_building":
                result.append(
                    BuildBuildingAction(
                        location_id=d["location_id"],
                        building_type=BuildingType(d["building_type"]),
                    )
                )
            elif kind == "produce_unit":
                result.append(
                    ProduceUnitAction(
                        location_id=d["location_id"],
                        unit_type=UnitType(d["unit_type"]),
                    )
                )
            elif kind == "move_unit":
                result.append(
                    MoveUnitAction(
                        unit_id=d["unit_id"],
                        target_location_id=d["target_location_id"],
                    )
                )
            elif kind == "cancel_construction":
                result.append(
                    CancelConstructionAction(
                        construction_site_id=d["construction_site_id"],
                    )
                )
            elif kind == "battle":
                result.append(
                    BattleAction(
                        location_id=d["location_id"],
                        target_login=d.get("target_login"),
                    )
                )
        return result
