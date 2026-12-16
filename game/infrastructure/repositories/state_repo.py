# infrastructure/repositories/state_repo.py
from __future__ import annotations

from pathlib import Path

from infrastructure.repositories.base import JsonFileRepository


class StateRepository:
    """
    Хранит снапшоты состояния по ходам:
    state/turn_NNN.json.
    """

    def __init__(self, session_dir: Path):
        self.dir = session_dir / "state"
        self.dir.mkdir(parents=True, exist_ok=True)

    def _path(self, turn: int) -> Path:
        return self.dir / f"turn_{turn:03d}.json"

    def save_snapshot(self, turn: int, data) -> None:
        JsonFileRepository(self._path(turn)).save_raw(data)

    def load_snapshot(self, turn: int):
        repo = JsonFileRepository(self._path(turn))
        if not repo.exists():
            return None
        return repo.load_raw()

    def list_snapshots(self) -> list[int]:
        turns = []
        for p in self.dir.glob("turn_*.json"):
            try:
                turns.append(int(p.stem.split("_")[1]))
            except (IndexError, ValueError):
                continue
        return sorted(turns)