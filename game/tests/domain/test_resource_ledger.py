from domain import stats as _stats
from domain.models import (
    BuildBuildingAction,
    Building,
    GameMap,
    Location,
    ProduceUnitAction,
)
from domain.resource_ledger import project_resources


def _map():
    star = Location(id="star_001", type="star", x=0, y=0)
    asteroid = Location(id="ast_001", type="asteroid_field", x=1, y=1)
    return GameMap(
        width=10, height=10,
        locations={"star_001": star, "ast_001": asteroid},
    )


def test_income_requires_gate():
    m = _map()
    b = Building(
        id="bld_001",
        type="extractor",
        owner="alice",
        location_id="ast_001",
    )
    proj = project_resources("alice", {"metal": 10, "crystals": 3}, [], [b], m)
    assert proj.income.get("metal", 0) == 0
    assert proj.income.get("crystals", 0) == 0


def test_income_from_extractor_in_gate_zone():
    m = _map()
    city = Building(
        id="b_city",
        type="city",
        owner="alice",
        location_id="star_001",
    )
    gate = Building(
        id="b_gate",
        type="gate",
        owner="alice",
        location_id="star_001",
    )
    ext = Building(
        id="b_ext",
        type="extractor",
        owner="alice",
        location_id="ast_001",
    )
    proj = project_resources("alice", {"metal": 10, "crystals": 3}, [], [city, gate, ext], m)
    assert proj.income.get("metal", 0) == 3


def test_spending_reduces_expected():
    m = _map()
    act = BuildBuildingAction(
        location_id="star_001", building_type="extractor"
    )
    proj = project_resources("alice", {"metal": 10, "crystals": 3}, [act], [], m)
    cost_metal = _stats.building_stats("extractor").get("cost", {}).get("metal", 0)
    assert proj.spent.get("metal", 0) == cost_metal
    assert proj.expected("metal") == 10 - cost_metal


def test_negative_expected_is_invalid():
    m = _map()
    act = ProduceUnitAction(location_id="star_001", unit_type="scout")
    proj = project_resources("alice", {"metal": 0, "crystals": 0}, [act], [], m)
    assert not proj.valid


def test_replace_cost_when_replaces_present():
    m = _map()
    hub = Building(
        id="b_hub",
        type="logistics_hub",
        owner="alice",
        location_id="star_001",
    )
    act = BuildBuildingAction(location_id="star_001", building_type="city")
    proj = project_resources("alice", {"metal": 20, "crystals": 10}, [act], [hub], m)
    assert proj.spent.get("metal") == 12
    assert proj.spent.get("crystals") == 5


def test_replace_cost_when_replaces_present():
    m = _map()
    hub = Building(
        id="b_hub",
        type="logistics_hub",
        owner="alice",
        location_id="star_001",
    )
    act = BuildBuildingAction(location_id="star_001", building_type="city")
    proj = project_resources("alice", {"metal": 20, "crystals": 10}, [act], [hub], m)
    assert proj.spent.get("metal") == 12
    assert proj.spent.get("crystals") == 5
