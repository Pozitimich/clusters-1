# infrastructure/repositories/session_repo.py
from __future__ import annotations

from pathlib import Path

from domain.errors import SessionNotFound
from infrastructure.repositories.base import JsonFileRepository


class SessionRepository(JsonFileRepository):
    """Хранит session.json — общие данные сессии (id, статус, ход, игроки)."""

    def __init__(self, session_dir: Path):
        super().__init__(session_dir / "session.json")
        self.session_dir = session_dir

    def ensure_exists(self) -> None:
        if not self.path.exists():
            raise SessionNotFound(str(self.session_dir))