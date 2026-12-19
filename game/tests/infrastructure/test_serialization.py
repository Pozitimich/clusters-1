from domain.models import (
    Building,
    GameMap,
    Location,
    Player,
    Session,
    SessionStatus,
    Unit,
)
from infrastructure.serialization import (
    building_from_dict,
    building_to_dict,
    map_from_dict,
    map_to_dict,
    player_from_dict,
    player_to_dict,
    unit_from_dict,
    unit_to_dict,
)


def test_player_roundtrip():
    p = Player(
        login="alice",
        password_hash="x",
        letter="A",
        resources={"metal": 5, "crystals": 1},
    )
    assert player_from_dict(player_to_dict(p)) == p


def test_map_roundtrip():
    m = GameMap(
        width=10,
        height=10,
        locations={
            "star_001": Location(id="star_001", type="star", x=1, y=2, owner="alice"),
            "ast_001": Location(id="ast_001", type="asteroid_field", x=3, y=4),
            "cry_001": Location(id="cry_001", type="crystal_field", x=5, y=6),
        },
    )
    restored = map_from_dict(map_to_dict(m))
    assert set(restored.locations.keys()) == set(m.locations.keys())
    assert restored.locations["star_001"].owner == "alice"


def test_building_unit_roundtrip():
    b = Building(id="bld_001", type="extractor", owner="alice", location_id="star_001")
    assert building_from_dict(building_to_dict(b)) == b
    u = Unit(id="u1", type="scout", owner="alice", location_id="star_001")
    assert unit_from_dict(unit_to_dict(u)) == u
