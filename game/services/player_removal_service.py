from __future__ import annotations

from pathlib import Path

from infrastructure.repositories import (
    MapRepository,
    StateRepository,
)
from infrastructure.serialization import map_from_dict, map_to_dict
from services.session_service import SessionService


class PlayerRemovalService:
    """
    Удаляет игрока из сессии: юниты пропадают, здания становятся
    нейтральными (owner = None), владельцы локаций пересчитываются
    по фактическим верфям.
    """

    def __init__(self, session_service: SessionService, sessions_root: Path):
        self.session_service = session_service
        self.sessions_root = sessions_root

    def remove(self, session_id: str, login: str) -> bool:
        from domain import stats as _stats
        from domain.tags import TAG_CAN_PRODUCE, has_tag

        session = self.session_service.load_session(session_id)
        if login not in session.players:
            return False

        d = self.sessions_root / session_id
        state_repo = StateRepository(d)
        snapshot = state_repo.load_snapshot(session.turn) or {
            "buildings": {},
            "units": {},
            "construction_sites": {},
        }
        units = snapshot.setdefault("units", {})
        buildings = snapshot.setdefault("buildings", {})

        for uid in [uid for uid, u in units.items() if u.get("owner") == login]:
            units.pop(uid, None)
        for b in buildings.values():
            if b.get("owner") == login:
                b["owner"] = None

        session.players.pop(login, None)
        self.session_service.save_session(session)
        state_repo.save_snapshot(session.turn, snapshot)

        map_repo = MapRepository(d)
        game_map = map_from_dict(map_repo.load_raw())
        for loc in game_map.locations.values():
            shipyards = []
            for b in buildings.values():
                if b.get("location_id") != loc.id:
                    continue
                st = _stats.resolve_building_stats(b.get("type", ""))
                if has_tag(st, TAG_CAN_PRODUCE):
                    shipyards.append(b)
            if not shipyards:
                loc.owner = None
            else:
                loc.owner = shipyards[0].get("owner")
        map_repo.save_raw(map_to_dict(game_map))
        return True
