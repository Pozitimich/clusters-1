# services/start_placement_service.py
from __future__ import annotations

import random
from pathlib import Path

from domain import stats as _stats
from domain import stats as _stats
from domain.errors import NoFreeStarAvailable
from domain.game_rules import GameRules
from domain.models import (
    Building,
    Location,
    Unit,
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
    def __init__(self, session_service: SessionService, sessions_root: Path):
        self.session_service = session_service
        self.sessions_root = sessions_root

    def place_start(self, session_id: str, login: str) -> None:
        from domain.tags import TAG_STAR, has_tag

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

        occupied = set()
        for b in existing_buildings.values():
            occupied.add(b.get("location_id"))
        for u in existing_units.values():
            occupied.add(u.get("location_id"))
        for c in existing_sites.values():
            occupied.add(c.get("location_id"))

        def _is_star_loc(loc) -> bool:
            st = _stats.resolve_location_stats(loc.type)
            return has_tag(st, TAG_STAR)

        free_stars = [
            loc for loc in game_map.locations.values()
            if _is_star_loc(loc)
            and loc.id not in occupied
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
            star_type = reserve_star.type
            star = Location(id=f"star_{i:03d}", type=star_type, x=reserve_star.x, y=reserve_star.y)
            game_map.locations[star.id] = star
            game_map.version += 1
        else:
            star = rng.choice(free_stars)

        star.owner = login
        player = session.players[login]
        loadout = _stats.start_loadout()
        player.resources = dict(loadout.get("resources", {}))

        for btype_name, count in loadout.get("buildings", {}).items():
            for _ in range(count):
                bid = _next_id("bld", existing_buildings)
                b = Building(
                    id=bid,
                    type=btype_name,
                    owner=login,
                    location_id=star.id,
                )
                existing_buildings[bid] = building_to_dict(b)

        for utype_name, count in loadout.get("units", {}).items():
            for _ in range(count):
                uid = _next_id("unit", existing_units)
                u = Unit(
                    id=uid,
                    type=utype_name,
                    owner=login,
                    location_id=star.id,
                )
                existing_units[uid] = unit_to_dict(u)

        map_repo.save_raw(map_to_dict(game_map))
        self.session_service.save_session(session)
        state_repo.save_snapshot(session.turn, snapshot)
