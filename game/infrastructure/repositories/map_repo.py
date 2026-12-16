# infrastructure/repositories/map_repo.py
from __future__ import annotations

from pathlib import Path

from infrastructure.repositories.base import JsonFileRepository


class MapRepository(JsonFileRepository):
    """Хранит map.json — GameMap сессии."""

    def __init__(self, session_dir: Path):
        super().__init__(session_dir / "map.json")