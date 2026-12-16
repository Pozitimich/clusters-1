# infrastructure/repositories/players_repo.py
from __future__ import annotations

from pathlib import Path

from infrastructure.repositories.base import JsonFileRepository


class PlayersRepository(JsonFileRepository):
    """Хранит players.json — словарь login -> Player."""

    def __init__(self, session_dir: Path):
        super().__init__(session_dir / "players.json")