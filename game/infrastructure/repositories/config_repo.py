# infrastructure/repositories/config_repo.py
from __future__ import annotations

from pathlib import Path

from infrastructure.repositories.base import JsonFileRepository


class ConfigRepository(JsonFileRepository):
    """Хранит config.json — SessionConfig сессии."""

    def __init__(self, session_dir: Path):
        super().__init__(session_dir / "config.json")