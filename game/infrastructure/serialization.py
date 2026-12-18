# infrastructure/serialization.py
# Меняется только блок Session: players больше не пишутся в session.json.
from __future__ import annotations

from domain.models import (
    AsteroidField,
    Building,
    BuildingType,
    CrystalField,
    GameMap,
    LocationType,
    Player,
    Session,
    SessionStatus,
    Star,
    Unit,
    UnitType,
)


def player_to_dict(p: Player) -> dict:
    return {
        "login": p.login,
        "password_hash": p.password_hash,
        "letter": p.letter,
        "metal": p.metal,
        "crystals": p.crystals,
        "eliminated": p.eliminated,
        "pending_spawn": p.pending_spawn,
    }


def player_from_dict(d: dict) -> Player:
    return Player(
        login=d["login"],
        password_hash=d["password_hash"],
        letter=d["letter"],
        metal=d.get("metal", 0),
        crystals=d.get("crystals", 0),
        eliminated=d.get("eliminated", False),
        pending_spawn=d.get("pending_spawn", False),
    )


def session_to_dict(s: Session, config_to_dict) -> dict:
    """session.json — только метаданные, без игроков."""
    return {
        "id": s.id,
        "status": s.status.value,
        "turn": s.turn,
        "config": config_to_dict(s.config),
        "used_letters": list(s.used_letters),
        "registration_open": s.registration_open,
    }


def session_from_dict(d: dict, config_from_dict, players: dict[str, Player]) -> Session:
    """players приходят из players.json отдельно."""
    return Session(
        id=d["id"],
        status=SessionStatus(d["status"]),
        turn=d["turn"],
        config=config_from_dict(d["config"]),
        players=dict(players),
        used_letters=list(d.get("used_letters", [])),
        registration_open=d.get("registration_open", True),
    )


def location_to_dict(loc) -> dict:
    return {
        "id": loc.id,
        "type": loc.type.value,
        "x": loc.x,
        "y": loc.y,
        "owner": loc.owner,
    }


def location_from_dict(d: dict):
    t = LocationType(d["type"])
    if t is LocationType.STAR:
        return Star(id=d["id"], x=d["x"], y=d["y"], owner=d.get("owner"))
    if t is LocationType.ASTEROID_FIELD:
        return AsteroidField(id=d["id"], x=d["x"], y=d["y"], owner=d.get("owner"))
    if t is LocationType.CRYSTAL_FIELD:
        return CrystalField(id=d["id"], x=d["x"], y=d["y"], owner=d.get("owner"))
    raise ValueError(f"unknown location type: {t}")


def map_to_dict(m: GameMap) -> dict:
    return {
        "width": m.width,
        "height": m.height,
        "locations": {lid: location_to_dict(loc) for lid, loc in m.locations.items()},
        "reserve": [location_to_dict(loc) for loc in m.reserve_locations],
    }


def map_from_dict(d: dict) -> GameMap:
    return GameMap(
        width=d["width"],
        height=d["height"],
        locations={
            lid: location_from_dict(ld)
            for lid, ld in d.get("locations", {}).items()
        },
        reserve_locations=[
            location_from_dict(ld) for ld in d.get("reserve", [])
        ],
    )


def building_to_dict(b: Building) -> dict:
    return {
        "id": b.id,
        "type": b.type.value,
        "owner": b.owner,
        "location_id": b.location_id,
    }


def building_from_dict(d: dict) -> Building:
    return Building(
        id=d["id"],
        type=BuildingType(d["type"]),
        owner=d["owner"],
        location_id=d["location_id"],
    )


def unit_to_dict(u: Unit) -> dict:
    return {
        "id": u.id,
        "type": u.type.value,
        "owner": u.owner,
        "location_id": u.location_id,
        "route": list(u.route),
    }


def unit_from_dict(d: dict) -> Unit:
    return Unit(
        id=d["id"],
        type=UnitType(d["type"]),
        owner=d["owner"],
        location_id=d["location_id"],
        route=list(d.get("route", [])),
    )