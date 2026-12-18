# tests/domain/test_resource_ledger.py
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


def test_income_requires_gate():
    m = _map()
    asteroid = Star(id="ast_001", x=1, y=1)
    asteroid.type = LocationType.ASTEROID_FIELD
    m.locations["ast_001"] = asteroid
    b = Building(
        id="bld_001",
        type=BuildingType.EXTRACTOR,
        owner="alice",
        location_id="ast_001",
    )
    proj = project_resources("alice", 10, 3, [], [b], m)
    assert proj.income_metal == 0
    assert proj.income_crystals == 0


def test_income_from_extractor_in_gate_zone():
    m = _map()
    asteroid = Star(id="ast_001", x=1, y=1)
    asteroid.type = LocationType.ASTEROID_FIELD
    m.locations["ast_001"] = asteroid
    city = Building(
        id="b_city",
        type=BuildingType.CITY,
        owner="alice",
        location_id="star_001",
    )
    gate = Building(
        id="b_gate",
        type=BuildingType.GATE,
        owner="alice",
        location_id="star_001",
    )
    ext = Building(
        id="b_ext",
        type=BuildingType.EXTRACTOR,
        owner="alice",
        location_id="ast_001",
    )
    proj = project_resources("alice", 10, 3, [], [city, gate, ext], m)
    # город даёт +1 металл, добытчик +2 металла (локация в зоне с вратами)
    assert proj.income_metal == 3


def test_spending_reduces_expected():
    m = _map()
    act = BuildBuildingAction(
        location_id="star_001", building_type=BuildingType.EXTRACTOR
    )
    proj = project_resources("alice", 10, 3, [act], [], m)
    assert proj.spent_metal == GameRules.COST_METAL["extractor"]
    assert proj.expected_metal == 10 - GameRules.COST_METAL["extractor"]


def test_negative_expected_is_invalid():
    m = _map()
    act = ProduceUnitAction(location_id="star_001", unit_type=UnitType.SCOUT)
    proj = project_resources("alice", 0, 0, [act], [], m)
    assert not proj.valid
