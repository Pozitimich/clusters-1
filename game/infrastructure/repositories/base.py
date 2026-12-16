# infrastructure/repositories/base.py
from __future__ import annotations

from pathlib import Path

from infrastructure.atomic_writer import atomic_write_json, read_json


class JsonFileRepository:
    """Базовая обёртка над JSON-файлом."""

    def __init__(self, path: Path):
        self.path = path

    def exists(self) -> bool:
        return self.path.exists()

    def load_raw(self):
        return read_json(self.path)

    def save_raw(self, data) -> None:
        atomic_write_json(self.path, data)