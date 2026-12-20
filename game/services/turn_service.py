# services/turn_service.py
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from domain import stats as _stats
from domain.battle import resolve_battle
from domain.game_rules import GameRules
from domain.models import (
    Action,
    BattleAction,
    BuildBuildingAction,
    Building,
    CancelConstructionAction,
    ConstructionSite,
    DemolishAction,
    GameMap,
    MoveUnitAction,
    ProduceUnitAction,
    Session,
    SessionStatus,
    Unit,
)
from domain.resource_ledger import action_cost, compute_income
from domain.tags import expand_names
from domain.validation_rules import (
    _build_route,
    build_neighbor_graph,
    check_battle,
    check_build_building,
    check_cancel_construction,
    check_demolish,
    check_move_unit,
    check_produce_unit,
    owners_on_location,
)
from infrastructure.atomic_writer import read_json
from infrastructure.file_lock import exclusive_lock
from infrastructure.repositories.base import JsonFileRepository
from infrastructure.repositories import (
    LogRepository,
    MapRepository,
    MovesRepository,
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
from services.stats_cache import StatsCache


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
        self.stats_cache = StatsCache(sessions_root)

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
                    "replace_types": list(cs.replace_types),
                    "min_builder_level": cs.min_builder_level,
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
        JsonFileRepository(d / "map" / f"turn_{session.turn:03d}.json").save_raw(map_to_dict(game_map))
        state = self._load_state(session_id, session.turn)
        log_repo = LogRepository(d)
        orders_repo = OrdersRepository(d)
        overrides = self.stats_cache.overrides(session_id, session.turn)

        drafts: dict[str, list[Action]] = {}
        for login in session.players:
            raw = orders_repo.load_draft(session.turn, login)
            drafts[login] = self._actions_from_raw(raw or [])

        self._income_phase(session, state, game_map, overrides)
        self._construction_phase(session, state, game_map, drafts, log_repo, overrides)
        self._unit_production_phase(session, state, game_map, drafts, log_repo, overrides)
        moves = self._movement_phase(session, state, game_map, drafts, log_repo, overrides)
        self._battle_phase(session, state, game_map, drafts, log_repo, overrides)

        MapRepository(d).save_raw(map_to_dict(game_map))
        MovesRepository(d).save(session.turn, moves)
        JsonFileRepository(d / "map" / f"turn_{session.turn:03d}.json").save_raw(map_to_dict(game_map))

        session.turn += 1
        self._save_state(session_id, session.turn, state)
        JsonFileRepository(d / "map" / f"turn_{session.turn:03d}.json").save_raw(map_to_dict(game_map))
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

    def _income_phase(self, session, state, game_map, overrides=None):
        for login, player in session.players.items():
            income = compute_income(
                login, list(state.buildings.values()), game_map,
                list(state.units.values()), overrides,
            )
            for name, amount in income.items():
                player.resources[name] = player.resources.get(name, 0) + amount
    def _advance_building_sites(self, session, state: _State, overrides=None) -> None:
        def _refund(owner, st):
            player = session.players.get(owner)
            if player is None:
                return
            for name, amount in (st.get("demolish_refund") or {}).items():
                player.resources[name] = player.resources.get(name, 0) + amount

        finished: list[str] = []
        for sid, cs in list(state.construction_sites.items()):
            if cs.target_kind != "building":
                continue
            min_level = int(cs.min_builder_level or 0)
            if min_level > 0:
                has_builder = False
                for u in state.units.values():
                    if u.owner != cs.owner or u.location_id != cs.location_id:
                        continue
                    ust = _stats.resolve_unit_stats(
                        u.type, login=u.owner, object_id=u.id, overrides=overrides
                    )
                    if int(ust.get("builder_level", 0) or 0) >= min_level:
                        has_builder = True
                        break
                if not has_builder:
                    continue
            cs.turns_left -= 1
            if cs.turns_left <= 0:
                finished.append(sid)
        for sid in finished:
            cs = state.construction_sites.pop(sid)
            new_id = self._next_id("bld", state.buildings)
            state.buildings[new_id] = Building(
                id=new_id,
                type=cs.type_name,
                owner=cs.owner,
                location_id=cs.location_id,
            )
            replaces = set(cs.replace_types or [])
            if replaces:
                for bid, b in list(state.buildings.items()):
                    if bid == new_id:
                        continue
                    if (
                        b.location_id == cs.location_id
                        and b.owner == cs.owner
                        and b.type in replaces
                    ):
                        bst = _stats.resolve_building_stats(
                            b.type, login=b.owner, object_id=b.id, overrides=overrides
                        )
                        _refund(cs.owner, bst)
                        state.buildings.pop(bid, None)
                for uid, u in list(state.units.items()):
                    if (
                        u.location_id == cs.location_id
                        and u.owner == cs.owner
                        and u.type in replaces
                    ):
                        ust = _stats.resolve_unit_stats(
                            u.type, login=u.owner, object_id=u.id, overrides=overrides
                        )
                        _refund(cs.owner, ust)
                        state.units.pop(uid, None)
                for s_id, s in list(state.construction_sites.items()):
                    if (
                        s.location_id == cs.location_id
                        and s.owner == cs.owner
                        and s.target_kind == "building"
                        and s.type_name in replaces
                    ):
                        state.construction_sites.pop(s_id, None)
    def _construction_phase(self, session, state, game_map, drafts, log_repo, overrides=None):
        for login in sorted(session.players, key=lambda l: session.players[l].letter):
            for action in drafts.get(login, []):
                if isinstance(action, BuildBuildingAction):
                    reason = check_build_building(
                        login, action, game_map,
                        list(state.buildings.values()),
                        list(state.units.values()),
                        overrides,
                        list(state.construction_sites.values()),
                    )
                    if reason is not None:
                        self._log_rejected(log_repo, session, login, action, reason)
                        continue
                    player = session.players[login]
                    loc_buildings = [
                        b for b in state.buildings.values()
                        if b.location_id == action.location_id and b.owner == login
                    ]
                    loc_units = [
                        u for u in state.units.values()
                        if u.location_id == action.location_id and u.owner == login
                    ]
                    cost = action_cost(
                        action, overrides, loc_buildings, loc_units,
                        game_map=game_map, login=login,
                        buildings=list(state.buildings.values()),
                        units=list(state.units.values()),
                        construction_sites=list(state.construction_sites.values()),
                    )
                    from domain.validation_rules import select_build_option
                    opt_idx = select_build_option(
                        login, action.building_type, action.location_id,
                        game_map, list(state.buildings.values()),
                        list(state.units.values()), overrides,
                        list(state.construction_sites.values()),
                        option_index=action.option_index,
                    )
                    bst_for_site = _stats.resolve_building_stats(
                        action.building_type, login=login, overrides=overrides
                    )
                    replace_types = []
                    min_builder_level = 0
                    if opt_idx is not None:
                        opt = (bst_for_site.get("build_options") or [])[opt_idx]
                        groups = _stats.load_defaults().get("tag_groups", {})
                        replace_types = expand_names(opt.get("replace", []), groups)
                        min_builder_level = int(opt.get("min_builder_level", 0) or 0)
                    if any(player.resources.get(n, 0) < amt for n, amt in cost.items()):
                        self._log_rejected(
                            log_repo, session, login, action, "insufficient resources"
                        )
                        continue
                    for n, amt in cost.items():
                        player.resources[n] = player.resources.get(n, 0) - amt
                    site_id = self._next_id("cs", state.construction_sites)
                    st = _stats.resolve_building_stats(
                        action.building_type, login=login, overrides=overrides
                    )
                    turns = st.get("build_turns", 0)
                    state.construction_sites[site_id] = ConstructionSite(
                        id=site_id,
                        owner=login,
                        target_kind="building",
                        type_name=action.building_type,
                        location_id=action.location_id,
                        turns_left=turns,
                        started_turn=session.turn,
                        replace_types=list(replace_types),
                        min_builder_level=min_builder_level,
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
                    if cs.target_kind == "building":
                        st = _stats.resolve_building_stats(cs.type_name, login=login, overrides=overrides)
                    else:
                        st = _stats.resolve_unit_stats(cs.type_name, login=login, overrides=overrides)
                    for n, amt in (st.get("demolish_refund") or {}).items():
                        player.resources[n] = player.resources.get(n, 0) + amt
                elif isinstance(action, DemolishAction):
                    reason = check_demolish(
                        login, action,
                        list(state.buildings.values()),
                        list(state.units.values()),
                    )
                    if reason is not None:
                        self._log_rejected(log_repo, session, login, action, reason)
                        continue
                    player = session.players.get(login)
                    if action.target_kind == "building":
                        b = state.buildings.pop(action.target_id, None)
                        if b is not None and player is not None:
                            bst = _stats.resolve_building_stats(
                                b.type, login=b.owner, object_id=b.id, overrides=overrides
                            )
                            for name, amount in (bst.get("demolish_refund") or {}).items():
                                player.resources[name] = player.resources.get(name, 0) + amount
                    elif action.target_kind == "unit":
                        u = state.units.pop(action.target_id, None)
                        if u is not None and player is not None:
                            ust = _stats.resolve_unit_stats(
                                u.type, login=u.owner, object_id=u.id, overrides=overrides
                            )
                            for name, amount in (ust.get("demolish_refund") or {}).items():
                                player.resources[name] = player.resources.get(name, 0) + amount
        self._advance_building_sites(session, state, overrides)
    def _unit_production_phase(self, session, state, game_map, drafts, log_repo, overrides=None):
        for login in sorted(session.players, key=lambda l: session.players[l].letter):
            for action in drafts.get(login, []):
                if not isinstance(action, ProduceUnitAction):
                    continue
                reason = check_produce_unit(
                    login, action, game_map,
                    list(state.buildings.values()),
                    list(state.construction_sites.values()),
                    overrides,
                )
                if reason is not None:
                    self._log_rejected(log_repo, session, login, action, reason)
                    continue
                player = session.players[login]
                cost = action_cost(action, overrides)
                if any(player.resources.get(n, 0) < amt for n, amt in cost.items()):
                    self._log_rejected(
                        log_repo, session, login, action, "insufficient resources"
                    )
                    continue
                for n, amt in cost.items():
                    player.resources[n] = player.resources.get(n, 0) - amt
                site_id = self._next_id("cs", state.construction_sites)
                st = _stats.resolve_unit_stats(
                    action.unit_type, login=login, overrides=overrides
                )
                turns = st.get("build_turns", 0)
                state.construction_sites[site_id] = ConstructionSite(
                    id=site_id,
                    owner=login,
                    target_kind="unit",
                    type_name=action.unit_type,
                    location_id=action.location_id,
                    turns_left=turns,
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
                type=cs.type_name,
                owner=cs.owner,
                location_id=cs.location_id,
            )
    def _movement_phase(self, session, state, game_map, drafts, log_repo, overrides=None):
        moved_units: set[str] = set()
        moves: list[dict] = []
        _pre_positions = {u.id: u.location_id for u in state.units.values()}
        _pre_by_loc: dict[str, list[str]] = {}
        for u in sorted(state.units.values(), key=lambda x: x.id):
            _pre_by_loc.setdefault(u.location_id, []).append(u.id)
        for login in sorted(session.players, key=lambda l: session.players[l].letter):
            for action in drafts.get(login, []):
                if not isinstance(action, MoveUnitAction):
                    continue
                reason = check_move_unit(
                    login, action, game_map,
                    list(state.units.values()), moved_units,
                    overrides=overrides,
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
                    st = _stats.resolve_unit_stats(
                        unit.type, login=unit.owner, object_id=unit.id, overrides=overrides
                    )
                    unit_range = st.get("range", 0)
                    dist = ((source.x - target.x) ** 2 + (source.y - target.y) ** 2) ** 0.5
                    if dist <= unit_range:
                        unit.location_id = action.target_location_id
                        unit.route = []
                    else:
                        unit.route = list(action.route)
                moved_units.add(unit.id)

        for unit in state.units.values():
            if not unit.route:
                continue
            next_loc = unit.route.pop(0)
            unit.location_id = next_loc

        _post_by_loc: dict[str, list[str]] = {}
        for u in sorted(state.units.values(), key=lambda x: x.id):
            _post_by_loc.setdefault(u.location_id, []).append(u.id)
        for u in state.units.values():
            prev = _pre_positions.get(u.id)
            if prev is not None and prev != u.location_id:
                from_list = _pre_by_loc.get(prev, [])
                to_list = _post_by_loc.get(u.location_id, [])
                moves.append({
                    "unit_id": u.id,
                    "owner": u.owner,
                    "from_location_id": prev,
                    "to_location_id": u.location_id,
                    "route": list(u.route),
                    "from_index": from_list.index(u.id) if u.id in from_list else -1,
                    "to_index": to_list.index(u.id) if u.id in to_list else -1,
                })
        return moves
    def _battle_phase(self, session, state, game_map, drafts, log_repo, overrides=None):
        battles: list[tuple[str, str, str | None]] = []
        for login in sorted(session.players, key=lambda l: session.players[l].letter):
            for action in drafts.get(login, []):
                if not isinstance(action, BattleAction):
                    continue
                reason = check_battle(
                    login, action, game_map,
                    list(state.buildings.values()),
                    list(state.units.values()),
                    overrides,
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
                overrides,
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

        self._recompute_location_owners(state, game_map, overrides)
        self._remove_players_without_shipyard(session, state, log_repo)
    def _recompute_location_owners(self, state: _State, game_map: GameMap, overrides=None) -> None:
        from domain.tags import TAG_CAN_PRODUCE, has_tag

        for loc in game_map.locations.values():
            owner = None
            for b in state.buildings.values():
                if b.location_id != loc.id:
                    continue
                st = _stats.resolve_building_stats(
                    b.type, login=b.owner, object_id=b.id, overrides=overrides
                )
                if has_tag(st, TAG_CAN_PRODUCE):
                    owner = b.owner
                    break
            loc.owner = owner
    def _remove_players_without_shipyard(self, session, state, log_repo, overrides=None):
        from domain.tags import TAG_CAN_PRODUCE, has_tag

        for login in list(session.players.keys()):
            has_shipyard = False
            for b in state.buildings.values():
                if b.owner != login:
                    continue
                st = _stats.resolve_building_stats(
                    b.type, login=b.owner, object_id=b.id, overrides=overrides
                )
                if has_tag(st, TAG_CAN_PRODUCE):
                    has_shipyard = True
                    break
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
                        building_type=d["building_type"],
                        option_index=d.get("option_index"),
                    )
                )
            elif kind == "produce_unit":
                result.append(
                    ProduceUnitAction(
                        location_id=d["location_id"],
                        unit_type=d["unit_type"],
                    )
                )
            elif kind == "move_unit":
                result.append(
                    MoveUnitAction(
                        unit_id=d["unit_id"],
                        target_location_id=d["target_location_id"],
                        route=list(d.get("route") or []),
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
            elif kind == "demolish":
                result.append(
                    DemolishAction(
                        target_kind=d.get("target_kind", ""),
                        target_id=d.get("target_id", ""),
                    )
                )
        return result
