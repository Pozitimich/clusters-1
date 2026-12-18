# domain/resource_ledger.py
from __future__ import annotations

from dataclasses import dataclass

from domain.game_rules import GameRules
from domain.logistics import location_in_logistics_zone
from domain.models import (
    Action,
    BuildBuildingAction,
    Building,
    BuildingType,
    GameMap,
    LocationType,
    ProduceUnitAction,
)


@dataclass
class ResourceProjection:
    current_metal: int = 0
    current_crystals: int = 0
    income_metal: int = 0
    income_crystals: int = 0
    spent_metal: int = 0
    spent_crystals: int = 0

    @property
    def expected_metal(self) -> int:
        return self.current_metal + self.income_metal - self.spent_metal

    @property
    def expected_crystals(self) -> int:
        return self.current_crystals + self.income_crystals - self.spent_crystals

    @property
    def valid(self) -> bool:
        return self.expected_metal >= 0 and self.expected_crystals >= 0


def compute_income(
    login: str,
    buildings: list[Building],
    game_map: GameMap,
) -> tuple[int, int]:
    """
    Доход за ход:
    - город: +1 металл;
    - добытчик на астероидах/кристаллах: +2 ресурса, но только если
      локация в зоне логистики, соединённой с вратами.
    """
    metal = 0
    crystals = 0
    for b in buildings:
        if b.owner != login:
            continue

        if b.type is BuildingType.CITY:
            metal += GameRules.CITY_INCOME["metal"]
            continue

        if b.type is not BuildingType.EXTRACTOR:
            continue

        in_zone, connected = location_in_logistics_zone(
            login, b.location_id, game_map, buildings
        )
        if not (in_zone and connected):
            continue

        loc = game_map.locations.get(b.location_id)
        if loc is None:
            continue
        if loc.type is LocationType.ASTEROID_FIELD:
            metal += GameRules.EXTRACTOR_INCOME["asteroid_field"]["metal"]
        elif loc.type is LocationType.CRYSTAL_FIELD:
            crystals += GameRules.EXTRACTOR_INCOME["crystal_field"]["crystals"]
    return metal, crystals


def action_cost(action: Action) -> tuple[int, int]:
    if isinstance(action, BuildBuildingAction):
        name = action.building_type.value
    elif isinstance(action, ProduceUnitAction):
        name = action.unit_type.value
    else:
        return 0, 0
    return GameRules.COST_METAL.get(name, 0), GameRules.COST_CRYSTALS.get(name, 0)


def project_resources(
    login: str,
    current_metal: int,
    current_crystals: int,
    actions: list[Action],
    buildings: list[Building],
    game_map: GameMap,
) -> ResourceProjection:
    income_metal, income_crystals = compute_income(login, buildings, game_map)
    spent_metal = 0
    spent_crystals = 0
    for action in actions:
        m, c = action_cost(action)
        spent_metal += m
        spent_crystals += c
    return ResourceProjection(
        current_metal=current_metal,
        current_crystals=current_crystals,
        income_metal=income_metal,
        income_crystals=income_crystals,
        spent_metal=spent_metal,
        spent_crystals=spent_crystals,
    )
