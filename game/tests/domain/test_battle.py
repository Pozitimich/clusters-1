# tests/domain/test_battle.py
from domain.battle import resolve_battle
from domain.models import Building, BuildingType, Unit, UnitType


def _unit(uid, owner, loc="loc1"):
    return Unit(id=uid, type=UnitType.SCOUT, owner=owner, location_id=loc)


def _building(bid, owner, btype=BuildingType.EXTRACTOR, loc="loc1"):
    return Building(id=bid, type=btype, owner=owner, location_id=loc)


def test_win_destroys_loser_units_and_transfers_buildings():
    units = [_unit("a1", "alice"), _unit("b1", "bob")]
    buildings = [_building("bld_b", "bob")]
    # alice power 2, bob 2 + 1 = 3 -> bob wins? Wait: units 2 vs 2, building +1 bob.
    # alice 2, bob 3 -> bob wins. Let's instead give alice 2 units.
    units = [_unit("a1", "alice"), _unit("a2", "alice"), _unit("b1", "bob")]
    buildings = [_building("bld_b", "bob")]
    # alice 4, bob 3 -> alice wins
    res = resolve_battle("alice", "bob", "loc1", buildings, units)
    assert res.winner == "alice"
    assert "b1" in res.destroyed_units
    assert res.buildings_to_new_owner.get("bld_b") == "alice"


def test_tie_destroys_both_sides_losses():
    units = [_unit("a1", "alice"), _unit("b1", "bob")]
    res = resolve_battle("alice", "bob", "loc1", [], units)
    # powers 2 vs 2, x=1 each, scout power 2 > 1 -> no units destroyed
    assert res.winner is None
    assert res.destroyed_units == []
