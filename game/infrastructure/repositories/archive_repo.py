# infrastructure/repositories/archive_repo.py
from __future__ import annotations

from pathlib import Path

from infrastructure.repositories.base import JsonFileRepository


class ArchiveRepository(JsonFileRepository):
    """Хранит archive/final_map.json."""

    def __init__(self, session_dir: Path):
        super().__init__(session_dir / "archive" / "final_map.json")