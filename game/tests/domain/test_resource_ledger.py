from domain.game_rules import GameRules
from domain.models import (
    BuildBuildingAction,
    Building,
    BuildingType,
    GameMap,
    LocationType,
    ProduceUnitAction,
    Star,
    UnitType,
)
from domain.resource_ledger import project_resources


def _map():
    star = Star(id="star_001", x=0, y=0)
    return GameMap(width=10, height=10, locations={"star_001": star})


def test_income_from_existing_extractor():
    m = _map()
    asteroid = Star(id="ast_001", x=1, y=1)
    # подменяем тип вручную для простоты
    asteroid.type = LocationType.ASTEROID_FIELD
    m.locations["ast_001"] = asteroid
    b = Building(id="bld_001", type=BuildingType.EXTRACTOR, owner="alice", location_id="ast_001")
    proj = project_resources("alice", 10, 3, [], [b], m)
    assert proj.income_metal == 1
    assert proj.income_crystals == 0
    assert proj.expected_metal == 11


def test_spending_reduces_expected():
    m = _map()
    act = BuildBuildingAction(location_id="star_001", building_type=BuildingType.EXTRACTOR)
    proj = project_resources("alice", 10, 3, [act], [], m)
    assert proj.spent_metal == GameRules.COST_METAL["extractor"]
    assert proj.expected_metal == 10 - GameRules.COST_METAL["extractor"]


def test_negative_expected_is_invalid():
    m = _map()
    act = ProduceUnitAction(location_id="star_001", unit_type=UnitType.SCOUT)
    proj = project_resources("alice", 0, 0, [act], [], m)
    assert not proj.valid
