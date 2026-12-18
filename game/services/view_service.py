# services/view_service.py
from __future__ import annotations

import time
from pathlib import Path

from domain.game_rules import GameRules, player_color_for_letter
from domain.logistics import location_in_logistics_zone
from domain.models import (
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
    Unit,
)
from infrastructure.repositories import MapRepository, OrdersRepository, StateRepository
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
    PlayerView,
    ResourceProjectionView,
    RulesView,
    UnitView,
)

from services.order_validation_service import OrderValidationService
from services.session_service import SessionService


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

    def build_view(self, session_id: str, login: str) -> GameViewModel:
        _t0 = time.perf_counter()

        session = self.session_service.load_session(session_id)
        d = self.sessions_root / session_id

        game_map: GameMap = map_from_dict(MapRepository(d).load_raw())
        raw_state = StateRepository(d).load_snapshot(session.turn) or {}
        buildings = [
            building_from_dict(x) for x in raw_state.get("buildings", {}).values()
        ]
        units = [unit_from_dict(x) for x in raw_state.get("units", {}).values()]
        construction_sites = [
            ConstructionSite(**x)
            for x in raw_state.get("construction_sites", {}).values()
        ]

        player = session.players[login]
        raw_draft = OrdersRepository(d).load_draft(session.turn, login) or []
        actions = self._actions_from_raw(raw_draft)

        validation = self.validation_service.validate(session_id, login, actions)
        projection = validation.projection

        player_view = PlayerView(
            login=player.login,
            letter=player.letter,
            color=player_color_for_letter(player.letter),
            metal=ResourceProjectionView(
                current=projection.current_metal,
                income=projection.income_metal,
                spent=projection.spent_metal,
                expected=projection.expected_metal,
            ),
            crystals=ResourceProjectionView(
                current=projection.current_crystals,
                income=projection.income_crystals,
                spent=projection.spent_crystals,
                expected=projection.expected_crystals,
            ),
        )

        locations_view = self._build_locations(
            session, login, game_map, buildings, units, construction_sites
        )
        available_actions = [
            ActionDescriptorView(
                kind=a.kind,
                location_id=a.location_id,
                type_name=a.type_name,
                label=a.label,
            )
            for a in validation.available_actions
        ]
        draft_view = [self._draft_action_to_view(a) for a in actions]
        rules = RulesView(
            cost_metal=dict(GameRules.COST_METAL),
            cost_crystals=dict(GameRules.COST_CRYSTALS),
            build_turns=dict(GameRules.BUILD_TURNS),
            scout_range=GameRules.SCOUT_RANGE,
            buildable_buildings={k: sorted(v) for k, v in GameRules.BUILDABLE_BUILDINGS.items()},
            extractor_income=dict(GameRules.EXTRACTOR_INCOME),
            player_colors=list(GameRules.PLAYER_COLORS),
            player_letters=GameRules.PLAYER_LETTERS,
            unit_power=dict(GameRules.UNIT_POWER),
            building_power=dict(GameRules.BUILDING_POWER),
            logistics_radius=GameRules.LOGISTICS_RADIUS,
            logistics_connect_radius=2 * GameRules.LOGISTICS_RADIUS,
            city_income=dict(GameRules.CITY_INCOME),
        )
        _dt = time.perf_counter() - _t0
        print(f"[build_view] session={session_id} login={login} took {_dt:.3f}s")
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
        )

    def _build_locations(
        self, session, login, game_map, buildings, units, construction_sites
    ) -> list[LocationView]:
        letter_by_login = {p.login: p.letter for p in session.players.values()}
        result: list[LocationView] = []
        for loc in sorted(game_map.locations.values(), key=lambda l: l.id):
            loc_buildings = [b for b in buildings if b.location_id == loc.id]
            loc_units = [u for u in units if u.location_id == loc.id]
            loc_sites = [c for c in construction_sites if c.location_id == loc.id]

            shipyard = next(
                (b for b in loc_buildings if b.type is BuildingType.SHIPYARD),
                None,
            )
            owner_login = shipyard.owner if shipyard is not None else None
            owner_letter = None
            owner_color = None
            if owner_login is not None and owner_login in letter_by_login:
                owner_letter = letter_by_login[owner_login]
                owner_color = player_color_for_letter(owner_letter)

            _in_zone, connected = location_in_logistics_zone(
                login, loc.id, game_map, buildings
            )

            result.append(
                LocationView(
                    id=loc.id,
                    type=loc.type.value,
                    x=loc.x,
                    y=loc.y,
                    owner_letter=owner_letter,
                    owner_color=owner_color,
                    buildings=[
                        BuildingView(
                            id=b.id,
                            type=b.type.value,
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
                            type=u.type.value,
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
                            cancellable=(
                                c.owner == login and c.started_turn == session.turn
                            ),
                        )
                        for c in loc_sites
                    ],
                    logistics_connected=connected,
                )
            )
        return result

    @staticmethod
    def _draft_action_to_view(action) -> DraftActionView:
        if isinstance(action, BuildBuildingAction):
            return DraftActionView(
                kind="build_building",
                location_id=action.location_id,
                type_name=action.building_type.value,
            )
        if isinstance(action, ProduceUnitAction):
            return DraftActionView(
                kind="produce_unit",
                location_id=action.location_id,
                type_name=action.unit_type.value,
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
        return DraftActionView(kind="unknown")

    @staticmethod
    def _actions_from_raw(raw: list[dict]):
        from domain.models import BuildingType, UnitType

        result = []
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
