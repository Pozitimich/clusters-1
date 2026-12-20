# infrastructure/repositories/moves_repo.py
from __future__ import annotations

from pathlib import Path

from infrastructure.repositories.base import JsonFileRepository


class MovesRepository:
    """Хранит перемещения за ход: moves/turn_NNN.json."""

    def __init__(self, session_dir: Path):
        self.dir = session_dir / "moves"

    def _path(self, turn: int) -> Path:
        return self.dir / f"turn_{turn:03d}.json"

    def save(self, turn: int, data) -> None:
        JsonFileRepository(self._path(turn)).save_raw(data)

    def load(self, turn: int):
        repo = JsonFileRepository(self._path(turn))
        if not repo.exists():
            return None
        return repo.load_raw()
