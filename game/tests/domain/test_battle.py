from domain.battle import resolve_battle
from domain.models import Building, Unit


def _unit(uid, owner, loc="loc1"):
    return Unit(id=uid, type="scout", owner=owner, location_id=loc)


def _building(bid, owner, btype="extractor", loc="loc1"):
    return Building(id=bid, type=btype, owner=owner, location_id=loc)


def test_win_destroys_loser_units_and_transfers_buildings():
    units = [_unit("a1", "alice"), _unit("b1", "bob")]
    buildings = [_building("bld_b", "bob")]
    units = [_unit("a1", "alice"), _unit("a2", "alice"), _unit("b1", "bob")]
    buildings = [_building("bld_b", "bob")]
    res = resolve_battle("alice", "bob", "loc1", buildings, units)
    assert res.winner == "alice"
    assert "b1" in res.destroyed_units
    assert res.buildings_to_new_owner.get("bld_b") == "alice"


def test_tie_destroys_both_sides_losses():
    units = [_unit("a1", "alice"), _unit("b1", "bob")]
    res = resolve_battle("alice", "bob", "loc1", [], units)
    assert res.winner is None
    assert res.destroyed_units == []
