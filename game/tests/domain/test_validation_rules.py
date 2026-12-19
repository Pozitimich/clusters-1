from __future__ import annotations

from domain import stats as _stats
from domain.models import (
    BuildBuildingAction,
    Building,
    GameMap,
    Location,
    ProduceUnitAction,
    Unit,
)
from domain.validation_rules import (
    check_build_building,
    check_produce_unit,
)


def _star_with_owner(owner="alice"):
    loc = Location(id="star_001", type="star", x=0, y=0, owner=owner)
    return GameMap(width=10, height=10, locations={"star_001": loc})


def test_build_requires_either_building_or_dominant_units():
    m = _star_with_owner()
    act = BuildBuildingAction(
        location_id="star_001", building_type="city"
    )
    assert check_build_building("alice", act, m, [], []) is not None


def test_build_allowed_with_existing_building():
    m = _star_with_owner()
    b = Building(
        id="bld_001",
        type="extractor",
        owner="alice",
        location_id="star_001",
    )
    act = BuildBuildingAction(
        location_id="star_001", building_type="city"
    )
    assert check_build_building("alice", act, m, [b], []) is None


def test_build_allowed_with_dominant_friendly_units():
    m = _star_with_owner()
    u1 = Unit(id="u1", type="scout", owner="alice", location_id="star_001")
    u2 = Unit(id="u2", type="scout", owner="alice", location_id="star_001")
    enemy = Unit(id="u3", type="scout", owner="bob", location_id="star_001")
    act = BuildBuildingAction(
        location_id="star_001", building_type="city"
    )
    assert check_build_building("alice", act, m, [], [u1, u2, enemy]) is None


def test_build_not_allowed_when_enemy_outnumbers():
    m = _star_with_owner()
    u1 = Unit(id="u1", type="scout", owner="alice", location_id="star_001")
    e1 = Unit(id="e1", type="scout", owner="bob", location_id="star_001")
    e2 = Unit(id="e2", type="scout", owner="bob", location_id="star_001")
    act = BuildBuildingAction(
        location_id="star_001", building_type="city"
    )
    assert check_build_building("alice", act, m, [], [u1, e1, e2]) is not None


def test_shipyard_requires_city():
    m = _star_with_owner()
    b = Building(
        id="bld_001",
        type="extractor",
        owner="alice",
        location_id="star_001",
    )
    act = BuildBuildingAction(
        location_id="star_001", building_type="shipyard"
    )
    assert check_build_building("alice", act, m, [b], []) is not None


def test_shipyard_allowed_with_city():
    m = _star_with_owner()
    city = Building(
        id="bld_city",
        type="city",
        owner="alice",
        location_id="star_001",
    )
    act = BuildBuildingAction(
        location_id="star_001", building_type="shipyard"
    )
    assert check_build_building("alice", act, m, [city], []) is None


def test_produce_requires_own_shipyard():
    m = _star_with_owner()
    act = ProduceUnitAction(
        location_id="star_001", unit_type="scout"
    )
    assert check_produce_unit("alice", act, m, [], []) is not None
    shipyard = Building(
        id="bld_001",
        type="shipyard",
        owner="alice",
        location_id="star_001",
    )
    assert check_produce_unit("alice", act, m, [shipyard], []) is None
