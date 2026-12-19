from __future__ import annotations

from pathlib import Path

from infrastructure.repositories.base import JsonFileRepository


class OverridesRepository(JsonFileRepository):
    """Хранит overrides.json — слои overrides сессии."""

    def __init__(self, session_dir: Path):
        super().__init__(session_dir / "overrides.json")
