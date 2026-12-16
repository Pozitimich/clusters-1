# services/start_placement_service.py
from __future__ import annotations

import random
from pathlib import Path

from domain.errors import NoFreeStarAvailable
from domain.game_rules import GameRules
from domain.models import (
    Building,
    BuildingType,
    LocationType,
    Star,
    Unit,
    UnitType,
)
from infrastructure.repositories import MapRepository, StateRepository
from infrastructure.serialization import (
    building_to_dict,
    map_from_dict,
    map_to_dict,
    unit_to_dict,
)
from services.session_service import SessionService


def _next_id(prefix: str, store: dict) -> str:
    i = 1
    while f"{prefix}_{i:03d}" in store:
        i += 1
    return f"{prefix}_{i:03d}"


class StartPlacementService:
    """
    Ставит стартовый набор игрока на случайную свободную звезду.
    Стартовый набор берётся из GameRules.START_LOADOUT.
    id зданий и юнитов генерируются по глобальному снапшоту,
    чтобы не перезаписывать чужие объекты.
    """

    def __init__(self, session_service: SessionService, sessions_root: Path):
        self.session_service = session_service
        self.sessions_root = sessions_root

    def place_start(self, session_id: str, login: str) -> None:
        session = self.session_service.load_session(session_id)
        rng = random.Random(session.config.seed)
        d = self.sessions_root / session_id
        map_repo = MapRepository(d)
        game_map = map_from_dict(map_repo.load_raw())

        state_repo = StateRepository(d)
        snapshot = state_repo.load_snapshot(session.turn) or {
            "buildings": {},
            "units": {},
            "construction_sites": {},
        }
        existing_buildings = snapshot.setdefault("buildings", {})
        existing_units = snapshot.setdefault("units", {})
        existing_sites = snapshot.setdefault("construction_sites", {})

        occupied_location_ids = set()
        for b in existing_buildings.values():
            occupied_location_ids.add(b.get("location_id"))
        for u in existing_units.values():
            occupied_location_ids.add(u.get("location_id"))
        for c in existing_sites.values():
            occupied_location_ids.add(c.get("location_id"))

        free_stars = [
            loc for loc in game_map.locations.values()
            if loc.type is LocationType.STAR
            and loc.id not in occupied_location_ids
            and loc.owner is None
        ]

        use_reserve = session.config.spawn_mode == "reserve" or not free_stars

        if use_reserve:
            if not game_map.reserve_locations:
                raise NoFreeStarAvailable()
            reserve_star = game_map.reserve_locations.pop(0)
            i = 1
            while f"star_{i:03d}" in game_map.locations:
                i += 1
            star = Star(id=f"star_{i:03d}", x=reserve_star.x, y=reserve_star.y)
            game_map.locations[star.id] = star
        else:
            star = rng.choice(free_stars)

        star.owner = login

        player = session.players[login]
        loadout = GameRules.START_LOADOUT
        player.metal = loadout["metal"]
        player.crystals = loadout["crystals"]

        for btype_name, count in loadout["buildings"].items():
            for _ in range(count):
                bid = _next_id("bld", existing_buildings)
                b = Building(
                    id=bid,
                    type=BuildingType(btype_name),
                    owner=login,
                    location_id=star.id,
                )
                existing_buildings[bid] = building_to_dict(b)

        for utype_name, count in loadout["units"].items():
            for _ in range(count):
                uid = _next_id("unit", existing_units)
                u = Unit(
                    id=uid,
                    type=UnitType(utype_name),
                    owner=login,
                    location_id=star.id,
                )
                existing_units[uid] = unit_to_dict(u)

        map_repo.save_raw(map_to_dict(game_map))
        self.session_service.save_session(session)
        state_repo.save_snapshot(session.turn, snapshot)