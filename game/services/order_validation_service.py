# services/order_validation_service.py
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from domain.actions import ActionDescriptor
from domain.game_rules import GameRules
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
    Unit,
    UnitType,
)
from domain.resource_ledger import ResourceProjection, project_resources
from domain.validation_rules import (
    ActionValidation,
    check_battle,
    check_build_building,
    check_cancel_construction,
    check_move_unit,
    check_produce_unit,
    owners_on_location,
)
from infrastructure.repositories import MapRepository, StateRepository
from infrastructure.serialization import (
    building_from_dict,
    map_from_dict,
    unit_from_dict,
)
from services.session_service import SessionService


@dataclass
class ValidationResult:
    projection: ResourceProjection
    action_results: list[ActionValidation] = field(default_factory=list)
    available_actions: list[ActionDescriptor] = field(default_factory=list)


class OrderValidationService:
    def __init__(self, session_service: SessionService, sessions_root: Path):
        self.session_service = session_service
        self.sessions_root = sessions_root

    def _load_state(self, session_id: str, turn: int):
        d = self.sessions_root / session_id
        game_map: GameMap = map_from_dict(MapRepository(d).load_raw())
        raw = StateRepository(d).load_snapshot(turn) or {}
        buildings = [
            building_from_dict(x) for x in raw.get("buildings", {}).values()
        ]
        units = [unit_from_dict(x) for x in raw.get("units", {}).values()]
        construction_sites = [
            ConstructionSite(**x)
            for x in raw.get("construction_sites", {}).values()
        ]
        return game_map, buildings, units, construction_sites

    def validate(self, session_id: str, login: str, actions: list) -> ValidationResult:
        session = self.session_service.load_session(session_id)
        game_map, buildings, units, construction_sites = self._load_state(
            session_id, session.turn
        )
        player = session.players[login]

        projection = project_resources(
            login=login,
            current_metal=player.metal,
            current_crystals=player.crystals,
            actions=actions,
            buildings=buildings,
            game_map=game_map,
        )

        drafts_with_moves: set[str] = set()
        results: list[ActionValidation] = []
        for idx, action in enumerate(actions):
            reason: str | None = None
            if isinstance(action, BuildBuildingAction):
                reason = check_build_building(login, action, game_map, buildings, units)
            elif isinstance(action, ProduceUnitAction):
                reason = check_produce_unit(
                    login, action, game_map, buildings, construction_sites
                )
            elif isinstance(action, MoveUnitAction):
                reason = check_move_unit(
                    login, action, game_map, units, drafts_with_moves
                )
                if reason is None:
                    drafts_with_moves.add(action.unit_id)
            elif isinstance(action, CancelConstructionAction):
                reason = check_cancel_construction(
                    login, action, construction_sites, session.turn
                )
            elif isinstance(action, BattleAction):
                reason = check_battle(login, action, game_map, buildings, units)
            else:
                reason = "unknown action"

            if reason is None and not projection.valid:
                reason = "insufficient resources"

            results.append(
                ActionValidation(index=idx, available=reason is None, reason=reason)
            )

        available = self._build_available_actions(
            login, game_map, buildings, units, construction_sites
        )
        return ValidationResult(
            projection=projection,
            action_results=results,
            available_actions=available,
        )

    def _build_available_actions(
        self,
        login: str,
        game_map: GameMap,
        buildings: list[Building],
        units: list[Unit],
        construction_sites: list[ConstructionSite],
    ) -> list[ActionDescriptor]:
        result: list[ActionDescriptor] = []

        for loc in game_map.locations.values():
            for bname in GameRules.BUILDABLE_BUILDINGS.get(loc.type.value, set()):
                btype = BuildingType(bname)
                probe = BuildBuildingAction(location_id=loc.id, building_type=btype)
                if check_build_building(login, probe, game_map, buildings, units) is None:
                    result.append(
                        ActionDescriptor(
                            kind="build_building",
                            location_id=loc.id,
                            type_name=bname,
                            label=f"Build {bname} at {loc.id}",
                        )
                    )

        for loc in game_map.locations.values():
            probe = ProduceUnitAction(location_id=loc.id, unit_type=UnitType.SCOUT)
            if check_produce_unit(
                login, probe, game_map, buildings, construction_sites
            ) is None:
                result.append(
                    ActionDescriptor(
                        kind="produce_unit",
                        location_id=loc.id,
                        type_name=UnitType.SCOUT.value,
                        label=f"Produce scout at {loc.id}",
                    )
                )

        for unit in units:
            if unit.owner != login:
                continue
            source = game_map.locations.get(unit.location_id)
            if source is None:
                continue
            for loc in game_map.locations.values():
                if loc.id == unit.location_id:
                    continue
                probe = MoveUnitAction(unit_id=unit.id, target_location_id=loc.id)
                if check_move_unit(login, probe, game_map, units, set()) is None:
                    result.append(
                        ActionDescriptor(
                            kind="move_unit",
                            location_id=loc.id,
                            type_name=unit.type.value,
                            label=f"Move {unit.id} to {loc.id}",
                        )
                    )

        # Бой: по одной записи на каждого противника на локации
        for loc in game_map.locations.values():
            owners = owners_on_location(loc.id, buildings, units)
            for enemy in owners:
                if enemy == login:
                    continue
                probe = BattleAction(location_id=loc.id, target_login=enemy)
                if check_battle(login, probe, game_map, buildings, units) is None:
                    result.append(
                        ActionDescriptor(
                            kind="battle",
                            location_id=loc.id,
                            type_name=enemy,
                            label=f"Battle {enemy} at {loc.id}",
                        )
                    )

        return result