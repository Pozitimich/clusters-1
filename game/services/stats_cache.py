from __future__ import annotations

from pathlib import Path
from typing import Any

from domain import stats as _stats
from infrastructure.repositories import OverridesRepository


class StatsCache:
    def __init__(self, sessions_root: Path):
        self.sessions_root = sessions_root
        self._cache: dict[tuple, dict[str, Any]] = {}
        self._overrides_cache: dict[str, dict[str, Any]] = {}
        self._mtime: dict[str, float] = {}
        self._turn: dict[str, int] = {}

    def overrides(self, session_id: str, turn: int) -> dict[str, Any]:
        p = self.sessions_root / session_id / "overrides.json"
        mtime = p.stat().st_mtime if p.exists() else -1.0
        if session_id in self._turn and self._turn[session_id] != turn:
            self._cache = {
                k: v for k, v in self._cache.items() if k[1] != session_id
            }
        if (
            session_id in self._overrides_cache
            and self._mtime.get(session_id) == mtime
            and self._turn.get(session_id) == turn
        ):
            return self._overrides_cache[session_id]
        repo = OverridesRepository(self.sessions_root / session_id)
        data = repo.load_raw() if repo.exists() else {}
        data.setdefault("all_players", {})
        data.setdefault("players", {})
        data.setdefault("objects", {})
        self._overrides_cache[session_id] = data
        self._mtime[session_id] = mtime
        self._turn[session_id] = turn
        return data

    def unit(self, session_id: str, turn: int, type_name: str,
             login: str | None = None, object_id: str | None = None) -> dict[str, Any]:
        key = ("unit", session_id, turn, type_name, login, object_id)
        if key not in self._cache:
            self._cache[key] = _stats.resolve_unit_stats(
                type_name, login=login, object_id=object_id,
                overrides=self.overrides(session_id, turn),
            )
        return self._cache[key]

    def building(self, session_id: str, turn: int, type_name: str,
                 login: str | None = None, object_id: str | None = None) -> dict[str, Any]:
        key = ("building", session_id, turn, type_name, login, object_id)
        if key not in self._cache:
            self._cache[key] = _stats.resolve_building_stats(
                type_name, login=login, object_id=object_id,
                overrides=self.overrides(session_id, turn),
            )
        return self._cache[key]

    def location(self, session_id: str, turn: int, type_name: str,
                 login: str | None = None) -> dict[str, Any]:
        key = ("location", session_id, turn, type_name, login)
        if key not in self._cache:
            self._cache[key] = _stats.resolve_location_stats(
                type_name, login=login,
                overrides=self.overrides(session_id, turn),
            )
        return self._cache[key]

    def resource(self, session_id: str, turn: int, name: str,
                 login: str | None = None) -> dict[str, Any]:
        key = ("resource", session_id, turn, name, login)
        if key not in self._cache:
            self._cache[key] = _stats.resolve_resource_stats(
                name, login=login,
                overrides=self.overrides(session_id, turn),
            )
        return self._cache[key]

    def invalidate(self, session_id: str | None = None) -> None:
        if session_id is None:
            self._cache.clear()
            self._overrides_cache.clear()
            self._mtime.clear()
            self._turn.clear()
        else:
            self._cache = {k: v for k, v in self._cache.items() if k[1] != session_id}
            self._overrides_cache.pop(session_id, None)
            self._mtime.pop(session_id, None)
            self._turn.pop(session_id, None)
