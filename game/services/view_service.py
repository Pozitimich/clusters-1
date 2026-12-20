from __future__ import annotations

from pathlib import Path

from domain import stats as _stats
from domain.game_rules import GameRules, player_color_for_letter
from domain.logistics import location_in_logistics_zone
from domain.models import (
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
    Unit,
)
from infrastructure.repositories import (
    MapRepository,
    MovesRepository,
    OrdersRepository,
    StateRepository,
)
from infrastructure.repositories.base import JsonFileRepository
from infrastructure.serialization import (
    building_from_dict,
    map_from_dict,
    unit_from_dict,
)
from rendering.view_model import (
    ActionDescriptorView,
    BuildingView,
    ConstructionSiteView,
    DraftActionView,
    GameViewModel,
    LocationView,
    MoveView,
    PlayerView,
    ResourceProjectionView,
    RulesView,
    UnitView,
)
from services.order_validation_service import OrderValidationService
from services.session_service import SessionService
from services.stats_cache import StatsCache


class ViewService:
    def __init__(
        self,
        session_service: SessionService,
        validation_service: OrderValidationService,
        sessions_root: Path,
    ):
        self.session_service = session_service
        self.validation_service = validation_service
        self.sessions_root = sessions_root
        self.stats_cache = StatsCache(sessions_root)

    def build_view(self, session_id: str, login: str, turn: int | None = None) -> GameViewModel:
        session = self.session_service.load_session(session_id)
        d = self.sessions_root / session_id
        viewing_turn = turn
        is_history = turn is not None and turn != session.turn
        state_turn = turn if turn is not None else session.turn
        overrides = self.stats_cache.overrides(session_id, session.turn)

        map_path = (d / "map" / f"turn_{state_turn:03d}.json") if is_history else (d / "map.json")
        if is_history and not map_path.exists():
            map_path = d / "map.json"
        game_map: GameMap = map_from_dict(JsonFileRepository(map_path).load_raw())
        raw_state = StateRepository(d).load_snapshot(state_turn) or {}
        buildings = [
            building_from_dict(x) for x in raw_state.get("buildings", {}).values()
        ]
        units = [unit_from_dict(x) for x in raw_state.get("units", {}).values()]
        construction_sites = [
            ConstructionSite(**x)
            for x in raw_state.get("construction_sites", {}).values()
        ]

        player = session.players[login]
        raw_draft = [] if is_history else (OrdersRepository(d).load_draft(session.turn, login) or [])
        actions = self._actions_from_raw(raw_draft)

        validation = self.validation_service.validate(
            session_id, login, actions, build_available=False
        )
        projection = validation.projection

        resources_view = {}
        for name in _stats.resource_types():
            resources_view[name] = ResourceProjectionView(
                current=projection.current.get(name, 0),
                income=projection.income.get(name, 0),
                spent=projection.spent.get(name, 0),
                expected=projection.expected(name),
            )
        player_view = PlayerView(
            login=player.login,
            letter=player.letter,
            color=player_color_for_letter(player.letter),
            resources=resources_view,
        )

        locations_view = self._build_locations(
            session, login, game_map, buildings, units, construction_sites, overrides
        )
        available_actions = []
        draft_view = [self._draft_action_to_view(a) for a in actions]
        rules = self._build_rules(login, overrides)
        moves = _build_moves(session, login, state_turn, is_history, self.sessions_root)

        return GameViewModel(
            session_id=session.id,
            turn=session.turn,
            status=session.status.value,
            registration_open=session.registration_open,
            player=player_view,
            locations=locations_view,
            available_actions=available_actions,
            draft=draft_view,
            map_width=game_map.width,
            map_height=game_map.height,
            rules=rules,
            map_version=game_map.version,
            moves=moves,
            viewing_turn=viewing_turn,
            is_history=is_history,
        )
    def _build_locations(
        self, session, login, game_map, buildings, units, construction_sites, overrides=None
    ) -> list[LocationView]:
        from domain.tags import TAG_CAN_PRODUCE, has_tag

        letter_by_login = {p.login: p.letter for p in session.players.values()}
        result: list[LocationView] = []
        for loc in sorted(game_map.locations.values(), key=lambda l: l.id):
            loc_buildings = [b for b in buildings if b.location_id == loc.id]
            loc_units = [u for u in units if u.location_id == loc.id]
            loc_sites = [c for c in construction_sites if c.location_id == loc.id]

            shipyard = None
            for b in loc_buildings:
                st = _stats.resolve_building_stats(
                    b.type, login=b.owner, object_id=b.id, overrides=overrides
                )
                if has_tag(st, TAG_CAN_PRODUCE):
                    shipyard = b
                    break
            owner_login = shipyard.owner if shipyard is not None else None
            if owner_login is None and loc_buildings:
                owners = sorted({b.owner for b in loc_buildings if b.owner})
                owner_login = owners[0] if owners else None
            owner_color = None
            if owner_login is not None and owner_login in letter_by_login:
                owner_color = player_color_for_letter(letter_by_login[owner_login])

            gate_owner = None
            for b in loc_buildings:
                st = _stats.resolve_building_stats(
                    b.type, login=b.owner, object_id=b.id, overrides=overrides
                )
                if has_tag(st, "gate"):
                    gate_owner = b.owner
                    break
            owner_letter = None
            gate_color = None
            if gate_owner is not None and gate_owner in letter_by_login:
                owner_letter = letter_by_login[gate_owner]
                gate_color = player_color_for_letter(owner_letter)


            in_zone, connected = location_in_logistics_zone(
                login, loc.id, game_map, buildings, units, overrides
            )

            result.append(
                LocationView(
                    id=loc.id,
                    type=loc.type,
                    x=loc.x,
                    y=loc.y,
                    owner_letter=owner_letter,
                    owner_color=owner_color,
                    gate_color=gate_color,
                    buildings=[
                        BuildingView(
                            id=b.id,
                            type=b.type,
                            owner_letter=letter_by_login.get(b.owner, "?"),
                            owner_color=player_color_for_letter(
                                letter_by_login.get(b.owner, "?")
                            ),
                            is_mine=b.owner == login,
                            owner_login=b.owner or "",
                        )
                        for b in loc_buildings
                    ],
                    units=[
                        UnitView(
                            id=u.id,
                            type=u.type,
                            owner_letter=letter_by_login.get(u.owner, "?"),
                            owner_color=player_color_for_letter(
                                letter_by_login.get(u.owner, "?")
                            ),
                            is_mine=u.owner == login,
                            owner_login=u.owner or "",
                            route=list(u.route),
                        )
                        for u in loc_units
                    ],
                    construction_sites=[
                        ConstructionSiteView(
                            id=c.id,
                            target_kind=c.target_kind,
                            type_name=c.type_name,
                            owner_letter=letter_by_login.get(c.owner, "?"),
                            owner_color=player_color_for_letter(
                                letter_by_login.get(c.owner, "?")
                            ),
                            is_mine=c.owner == login,
                            turns_left=c.turns_left,
                            cancellable=(c.owner == login),
                        )
                        for c in loc_sites
                    ],
                    logistics_connected=connected,
                    logistics_in_zone=in_zone,
                )
            )
        return result
    def _build_rules(self, login: str, overrides: dict | None = None) -> RulesView:
        defaults = _stats.load_defaults()
        locations: dict[str, dict] = {}
        for k in defaults.get("locations", {}).keys():
            st = _stats.resolve_location_stats(k, login=login, overrides=overrides)
            locations[k] = st
        resources: dict[str, dict] = {}
        for k in defaults.get("resources", {}).keys():
            st = _stats.resolve_resource_stats(k, login=login, overrides=overrides)
            resources[k] = st
        buildings: dict[str, dict] = {}
        for k in defaults.get("buildings", {}).keys():
            st = _stats.resolve_building_stats(k, login=login, overrides=overrides)
            buildings[k] = st
        units: dict[str, dict] = {}
        for k in defaults.get("units", {}).keys():
            st = _stats.resolve_unit_stats(k, login=login, overrides=overrides)
            units[k] = st
        radius = _stats.logistics_radius()
        return RulesView(
            locations=locations,
            resources=resources,
            buildings=buildings,
            units=units,
            player_colors=list(GameRules.PLAYER_COLORS),
            player_letters=GameRules.PLAYER_LETTERS,
            logistics_radius=radius,
            logistics_connect_radius=2 * radius,
            tag_groups=_stats.load_defaults().get("tag_groups", {}),
        )
    @staticmethod
    def _draft_action_to_view(action) -> DraftActionView:
        if isinstance(action, BuildBuildingAction):
            return DraftActionView(
                kind="build_building",
                location_id=action.location_id,
                type_name=action.building_type,
                option_index=action.option_index,
            )
        if isinstance(action, ProduceUnitAction):
            return DraftActionView(
                kind="produce_unit",
                location_id=action.location_id,
                type_name=action.unit_type,
            )
        if isinstance(action, MoveUnitAction):
            return DraftActionView(
                kind="move_unit",
                unit_id=action.unit_id,
                target_location_id=action.target_location_id,
            )
        if isinstance(action, CancelConstructionAction):
            return DraftActionView(
                kind="cancel_construction",
                construction_site_id=action.construction_site_id,
            )
        if isinstance(action, BattleAction):
            return DraftActionView(
                kind="battle",
                location_id=action.location_id,
                target_login=action.target_login,
            )
        if isinstance(action, DemolishAction):
            return DraftActionView(
                kind="demolish",
                target_kind=action.target_kind,
                target_id=action.target_id,
            )
        return DraftActionView(kind="unknown")
    @staticmethod
    def _actions_from_raw(raw: list[dict]):
        result = []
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
def _build_moves(session, login, state_turn, is_history, sessions_root):
    d = sessions_root / session.id
    moves_turn = (state_turn - 1) if is_history else (session.turn - 1)
    if moves_turn < 1:
        return []
    raw = MovesRepository(d).load(moves_turn) or []
    letter_by_login = {p.login: p.letter for p in session.players.values()}
    result = []
    for m in raw:
        owner = m.get("owner", "")
        letter = letter_by_login.get(owner, "?")
        result.append(
            MoveView(
                unit_id=m.get("unit_id", ""),
                owner_letter=letter,
                owner_color=player_color_for_letter(letter),
                from_location_id=m.get("from_location_id", ""),
                to_location_id=m.get("to_location_id", ""),
                is_mine=(owner == login),
                route=list(m.get("route", [])),
                from_index=int(m.get("from_index", -1)),
                to_index=int(m.get("to_index", -1)),
            )
        )
    return result
