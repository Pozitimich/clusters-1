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


def test_long_move_requires_route():
    from domain.models import Location, Unit, MoveUnitAction
    from domain.validation_rules import check_move_unit

    locs = {
        "loc_a": Location(id="loc_a", type="star", x=0, y=0),
        "loc_b": Location(id="loc_b", type="star", x=10, y=0),
    }
    m = GameMap(width=20, height=20, locations=locs)
    u = Unit(id="u1", type="scout", owner="alice", location_id="loc_a")
    act = MoveUnitAction(unit_id="u1", target_location_id="loc_b")
    assert check_move_unit("alice", act, m, [u], set()) is not None


def test_long_move_with_valid_route():
    from domain.models import Location, Unit, MoveUnitAction
    from domain.validation_rules import check_move_unit

    locs = {
        "loc_a": Location(id="loc_a", type="star", x=0, y=0),
        "loc_m": Location(id="loc_m", type="star", x=2, y=0),
        "loc_b": Location(id="loc_b", type="star", x=4, y=0),
    }
    m = GameMap(width=20, height=20, locations=locs)
    u = Unit(id="u1", type="scout", owner="alice", location_id="loc_a")
    act = MoveUnitAction(
        unit_id="u1", target_location_id="loc_b", route=["loc_m", "loc_b"]
    )
    assert check_move_unit("alice", act, m, [u], set()) is None


def test_long_move_with_invalid_route_step():
    from domain.models import Location, Unit, MoveUnitAction
    from domain.validation_rules import check_move_unit

    locs = {
        "loc_a": Location(id="loc_a", type="star", x=0, y=0),
        "loc_b": Location(id="loc_b", type="star", x=10, y=0),
    }
    m = GameMap(width=20, height=20, locations=locs)
    u = Unit(id="u1", type="scout", owner="alice", location_id="loc_a")
    act = MoveUnitAction(
        unit_id="u1", target_location_id="loc_b", route=["loc_b"]
    )
    assert check_move_unit("alice", act, m, [u], set()) is not None


def test_city_allowed_with_hub():
    m = _star_with_owner()
    hub = Building(
        id="bld_hub",
        type="logistics_hub",
        owner="alice",
        location_id="star_001",
    )
    act = BuildBuildingAction(
        location_id="star_001", building_type="city"
    )
    assert check_build_building("alice", act, m, [hub], []) is None


def test_hub_not_allowed_with_city_under_construction():
    from domain.models import ConstructionSite
    m = _star_with_owner()
    city_site = ConstructionSite(
        id="cs_city",
        owner="alice",
        target_kind="building",
        type_name="city",
        location_id="star_001",
        turns_left=2,
        started_turn=1,
    )
    act = BuildBuildingAction(
        location_id="star_001", building_type="logistics_hub"
    )
    # хаб нельзя строить, если город уже есть или строится (not_with)
    assert check_build_building(
        "alice", act, m, [], [], construction_sites=[city_site]
    ) is not None


def test_city_allowed_with_hub():
    m = _star_with_owner()
    hub = Building(
        id="bld_hub",
        type="logistics_hub",
        owner="alice",
        location_id="star_001",
    )
    act = BuildBuildingAction(
        location_id="star_001", building_type="city"
    )
    assert check_build_building("alice", act, m, [hub], []) is None


def test_hub_not_allowed_with_city_under_construction():
    from domain.models import ConstructionSite
    m = _star_with_owner()
    city_site = ConstructionSite(
        id="cs_city",
        owner="alice",
        target_kind="building",
        type_name="city",
        location_id="star_001",
        turns_left=2,
        started_turn=1,
    )
    act = BuildBuildingAction(
        location_id="star_001", building_type="logistics_hub"
    )
    # хаб нельзя строить, если город уже есть или строится (not_with)
    assert check_build_building(
        "alice", act, m, [], [], construction_sites=[city_site]
    ) is not None
def test_battle_single_enemy_checks_power_without_target_login():
    from domain.models import BattleAction, Location, Unit
    from domain.validation_rules import check_battle
    loc = Location(id="loc1", type="star", x=0, y=0)
    m = GameMap(width=10, height=10, locations={"loc1": loc})
    own = Unit(id="u1", type="scout", owner="alice", location_id="loc1")
    enemy1 = Unit(id="e1", type="scout", owner="bob", location_id="loc1")
    enemy2 = Unit(id="e2", type="scout", owner="bob", location_id="loc1")
    act = BattleAction(location_id="loc1")
    assert check_battle("alice", act, m, [], [own, enemy1, enemy2]) is not None
