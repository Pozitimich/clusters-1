from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from domain.actions import ActionDescriptor
from domain.game_rules import GameRules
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
    Unit,
)
from domain.resource_ledger import ResourceProjection, project_resources
from domain.validation_rules import (
    ActionValidation,
    build_neighbor_graph,
    build_reachable_from,
    check_battle,
    check_build_building,
    check_cancel_construction,
    check_demolish,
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
from services.stats_cache import StatsCache


@dataclass
class ValidationResult:
    projection: ResourceProjection
    action_results: list[ActionValidation] = field(default_factory=list)
    available_actions: list[ActionDescriptor] = field(default_factory=list)


class OrderValidationService:
    def __init__(self, session_service: SessionService, sessions_root: Path):
        self.session_service = session_service
        self.sessions_root = sessions_root
        self.stats_cache = StatsCache(sessions_root)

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

    def validate(
        self,
        session_id: str,
        login: str,
        actions: list,
        build_available: bool = False,
    ) -> ValidationResult:
        session = self.session_service.load_session(session_id)
        game_map, buildings, units, construction_sites = self._load_state(
            session_id, session.turn
        )
        player = session.players[login]
        overrides = self.stats_cache.overrides(session_id, session.turn)

        projection = project_resources(
            login=login,
            current_resources=dict(player.resources),
            actions=actions,
            buildings=buildings,
            game_map=game_map,
            units=units,
            overrides=overrides,
        )

        drafts_with_moves: set[str] = set()
        results: list[ActionValidation] = []
        for idx, action in enumerate(actions):
            reason: str | None = None
            if isinstance(action, BuildBuildingAction):
                reason = check_build_building(
                    login, action, game_map, buildings, units, overrides,
                    construction_sites,
                )
            elif isinstance(action, ProduceUnitAction):
                reason = check_produce_unit(
                    login, action, game_map, buildings, construction_sites, overrides
                )
            elif isinstance(action, MoveUnitAction):
                reason = check_move_unit(
                    login, action, game_map, units, drafts_with_moves,
                    overrides=overrides,
                )
                if reason is None:
                    drafts_with_moves.add(action.unit_id)
            elif isinstance(action, CancelConstructionAction):
                reason = check_cancel_construction(
                    login, action, construction_sites, session.turn
                )
            elif isinstance(action, BattleAction):
                reason = check_battle(login, action, game_map, buildings, units, overrides)
            elif isinstance(action, DemolishAction):
                reason = check_demolish(login, action, buildings, units, construction_sites)
            else:
                reason = "unknown action"

            if reason is None and not projection.valid:
                reason = "insufficient resources"

            results.append(
                ActionValidation(index=idx, available=reason is None, reason=reason)
            )

        available = (
            self._build_available_actions(
                login, game_map, buildings, units, construction_sites,
                neighbor_graph=None, overrides=overrides,
            )
            if build_available
            else []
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
        neighbor_graph: dict[str, list[str]] | None = None,
        overrides: dict | None = None,
    ) -> list[ActionDescriptor]:
        from domain import stats as _stats

        result: list[ActionDescriptor] = []

        for loc in game_map.locations.values():
            for bname in _stats.building_types():
                probe = BuildBuildingAction(
                    location_id=loc.id, building_type=bname
                )
                if check_build_building(
                    login, probe, game_map, buildings, units, overrides,
                    construction_sites,
                ) is None:
                    result.append(
                        ActionDescriptor(
                            kind="build_building",
                            location_id=loc.id,
                            type_name=bname,
                            label=f"Build {bname} at {loc.id}",
                        )
                    )

        for loc in game_map.locations.values():
            for uname in _stats.unit_types():
                probe = ProduceUnitAction(location_id=loc.id, unit_type=uname)
                if check_produce_unit(
                    login, probe, game_map, buildings, construction_sites, overrides
                ) is None:
                    result.append(
                        ActionDescriptor(
                            kind="produce_unit",
                            location_id=loc.id,
                            type_name=uname,
                            label=f"Produce {uname} at {loc.id}",
                        )
                    )

        for unit in units:
            if unit.owner != login:
                continue
            if unit.location_id not in game_map.locations:
                continue
            ust = _stats.resolve_unit_stats(unit.type, login=unit.owner, object_id=unit.id, overrides=overrides)
            unit_range = ust.get("range", 0)
            graph = build_neighbor_graph(game_map, unit_range)
            reachable = build_reachable_from(unit.location_id, graph)
            reachable.discard(unit.location_id)
            for loc_id in sorted(reachable):
                loc = game_map.locations.get(loc_id)
                if loc is None:
                    continue
                result.append(
                    ActionDescriptor(
                        kind="move_unit",
                        location_id=loc.id,
                        type_name=unit.type,
                        label=f"Move {unit.id} to {loc.id}",
                    )
                )

        for loc in game_map.locations.values():
            owners = owners_on_location(loc.id, buildings, units)
            for enemy in owners:
                if enemy == login:
                    continue
                probe = BattleAction(location_id=loc.id, target_login=enemy)
                if check_battle(login, probe, game_map, buildings, units, overrides) is None:
                    result.append(
                        ActionDescriptor(
                            kind="battle",
                            location_id=loc.id,
                            type_name=enemy,
                            label=f"Battle {enemy} at {loc.id}",
                        )
                    )

        return result
from domain import stats as _stats  # noqa: E402
