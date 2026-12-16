# infrastructure/repositories/orders_repo.py
from __future__ import annotations

from pathlib import Path

from infrastructure.repositories.base import JsonFileRepository


class OrdersRepository:
    """
    Хранит черновики приказов:
    orders/turn_NNN/player_X.json.
    """

    def __init__(self, session_dir: Path):
        self.dir = session_dir / "orders"

    def _path(self, turn: int, player_login: str) -> Path:
        return self.dir / f"turn_{turn:03d}" / f"player_{player_login}.json"

    def save_draft(self, turn: int, player_login: str, data) -> None:
        JsonFileRepository(self._path(turn, player_login)).save_raw(data)

    def load_draft(self, turn: int, player_login: str):
        repo = JsonFileRepository(self._path(turn, player_login))
        if not repo.exists():
            return None
        return repo.load_raw()

    def list_drafts(self, turn: int) -> list[str]:
        turn_dir = self.dir / f"turn_{turn:03d}"
        if not turn_dir.exists():
            return []
        return [p.stem[len("player_"):] for p in turn_dir.glob("player_*.json")]