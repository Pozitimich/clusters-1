from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

from infrastructure.repositories import OverridesRepository
from services.session_service import SessionService


class OverridesService:
    """
    Управление overrides.json сессии: слои all_players / players / objects.
    """

    def __init__(self, session_service: SessionService, sessions_root: Path):
        self.session_service = session_service
        self.sessions_root = sessions_root

    def _repo(self, session_id: str) -> OverridesRepository:
        return OverridesRepository(self.sessions_root / session_id)

    def load(self, session_id: str) -> dict[str, Any]:
        repo = self._repo(session_id)
        if not repo.exists():
            return {"all_players": {}, "players": {}, "objects": {}}
        data = repo.load_raw()
        data.setdefault("all_players", {})
        data.setdefault("players", {})
        data.setdefault("objects", {})
        return data

    def save(self, session_id: str, data: dict[str, Any]) -> None:
        self._repo(session_id).save_raw(data)

    def set_override(
        self,
        session_id: str,
        scope: str,
        target: str | None,
        stats: dict[str, Any],
        kind: str | None = None,
        type_name: str | None = None,
    ) -> dict[str, Any]:
        """
        scope: "all_players" | "player" | "object"
        target: для player — login; для object — id объекта; для all_players — None
        stats: словарь переопределяемых полей (мержится с существующими)
        kind/type_name: для player/all_players — kind ("units"|"buildings") и type_name;
                        для object — не нужны
        """
        data = self.load(session_id)
        if scope == "all_players":
            if kind is None or type_name is None:
                raise ValueError("all_players: kind and type_name required")
            cur = data["all_players"].setdefault(kind, {}).setdefault(type_name, {})
            data["all_players"][kind][type_name] = _merge(cur, stats)
        elif scope == "player":
            if not target or kind is None or type_name is None:
                raise ValueError("player: target, kind, type_name required")
            cur = (
                data["players"]
                .setdefault(target, {})
                .setdefault(kind, {})
                .setdefault(type_name, {})
            )
            data["players"][target][kind][type_name] = _merge(cur, stats)
        elif scope == "object":
            if not target:
                raise ValueError("object: target required")
            cur = data["objects"].get(target, {})
            data["objects"][target] = _merge(cur, stats)
        else:
            raise ValueError(f"unknown scope: {scope}")
        self.save(session_id, data)
        return data

    def clear_override(
        self,
        session_id: str,
        scope: str,
        target: str | None = None,
        kind: str | None = None,
        type_name: str | None = None,
    ) -> dict[str, Any]:
        data = self.load(session_id)
        if scope == "all_players":
            if kind and type_name:
                data["all_players"].get(kind, {}).pop(type_name, None)
        elif scope == "player":
            if target and kind and type_name:
                data["players"].get(target, {}).get(kind, {}).pop(type_name, None)
                if not data["players"].get(target, {}).get(kind):
                    data["players"].get(target, {}).pop(kind, None)
                if not data["players"].get(target):
                    data["players"].pop(target, None)
        elif scope == "object":
            if target:
                data["objects"].pop(target, None)
        self.save(session_id, data)
        return data


def _merge(lower: dict[str, Any], upper: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(lower)
    for k, v in upper.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out
