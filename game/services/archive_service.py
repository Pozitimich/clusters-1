# services/archive_service.py
from __future__ import annotations

from pathlib import Path

from domain.errors import SessionAlreadyArchived, SessionNotFinished
from domain.models import ConstructionSite, Session, SessionStatus
from infrastructure.repositories import (
    ArchiveRepository,
    MapRepository,
    StateRepository,
)
from infrastructure.serialization import (
    building_to_dict,
    map_from_dict,
    map_to_dict,
    player_to_dict,
    unit_to_dict,
)

from services.session_service import SessionService


class ArchiveService:
    """
    Переносит итоговую карту в архив, переводит статус в archived,
    закрывает доступ игрокам.
    """

    def __init__(self, session_service: SessionService, sessions_root: Path):
        self.session_service = session_service
        self.sessions_root = sessions_root

    def archive(self, session_id: str) -> Session:
        session = self.session_service.load_session(session_id)
        if session.status is SessionStatus.ARCHIVED:
            raise SessionAlreadyArchived(session_id)
        if session.status is not SessionStatus.FINISHED:
            raise SessionNotFinished(session_id)

        d = self.sessions_root / session_id
        game_map = map_from_dict(MapRepository(d).load_raw())
        raw_state = StateRepository(d).load_snapshot(session.turn) or {}

        archive_payload = {
            "map": map_to_dict(game_map),
            "state": raw_state,
            "players": {
                login: player_to_dict(p) for login, p in session.players.items()
            },
            "turn": session.turn,
        }
        ArchiveRepository(d).save_raw(archive_payload)

        session.status = SessionStatus.ARCHIVED
        self.session_service.save_session(session)
        return session