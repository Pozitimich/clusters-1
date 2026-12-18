# tests/domain/test_logistics.py
from domain.game_rules import GameRules
from domain.logistics import location_in_logistics_zone
from domain.models import (
    AsteroidField,
    Building,
    BuildingType,
    GameMap,
    Star,
)


def _map():
    return GameMap(
        width=20,
        height=20,
        locations={
            "star_001": Star(id="star_001", x=0, y=0),
            "ast_001": AsteroidField(id="ast_001", x=5, y=0),
            "ast_002": AsteroidField(id="ast_002", x=15, y=0),
        },
    )


def test_income_only_connected_to_gate():
    m = _map()
    buildings = [
        Building(id="b1", type=BuildingType.CITY, owner="alice", location_id="star_001"),
        Building(id="b2", type=BuildingType.GATE, owner="alice", location_id="star_001"),
    ]
    in_zone, connected = location_in_logistics_zone("alice", "ast_001", m, buildings)
    assert in_zone and connected
    in_zone2, connected2 = location_in_logistics_zone("alice", "ast_002", m, buildings)
    assert not in_zone2 or not connected2


def test_hub_connected_through_city_with_gate():
    m = _map()
    buildings = [
        Building(id="b1", type=BuildingType.CITY, owner="alice", location_id="star_001"),
        Building(id="b2", type=BuildingType.GATE, owner="alice", location_id="star_001"),
        Building(id="b3", type=BuildingType.LOGISTICS_HUB, owner="alice", location_id="ast_001"),
    ]
    in_zone, connected = location_in_logistics_zone("alice", "ast_001", m, buildings)
    assert in_zone and connected
