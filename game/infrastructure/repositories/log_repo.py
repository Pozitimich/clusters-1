# infrastructure/repositories/log_repo.py
from __future__ import annotations

import json
from pathlib import Path


class LogRepository:
    """
    Хранит логи хода: logs/turn_NNN.log.jsonl (по записи на строку).
    """

    def __init__(self, session_dir: Path):
        self.dir = session_dir / "logs"
        self.dir.mkdir(parents=True, exist_ok=True)

    def _path(self, turn: int) -> Path:
        return self.dir / f"turn_{turn:03d}.log.jsonl"

    def append(self, turn: int, entry: dict) -> None:
        with self._path(turn).open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def load(self, turn: int) -> list[dict]:
        path = self._path(turn)
        if not path.exists():
            return []
        with path.open("r", encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]