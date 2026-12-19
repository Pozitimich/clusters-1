from __future__ import annotations

from pathlib import Path

from domain import stats as _stats
from domain.models import (
    Building,
    ConstructionSite,
    ScoreReport,
    Session,
    Unit,
)
from domain.tags import TAG_INCOME_SOURCE, has_tag
from infrastructure.repositories import (
    OverridesRepository,
    ReportRepository,
    StateRepository,
)
from infrastructure.serialization import building_from_dict, unit_from_dict


class ScoringService:
    """
    Считает очки: сумма score_weight по всем готовым и строящимся
    объектам игрока + ресурсы (metal * weight + crystals * weight).
    Веса — из defaults.json (с учётом overrides).
    """

    def __init__(self, sessions_root: Path):
        self.sessions_root = sessions_root

    def _overrides(self, session: Session) -> dict:
        repo = OverridesRepository(self.sessions_root / session.id)
        if not repo.exists():
            return {}
        data = repo.load_raw()
        data.setdefault("all_players", {})
        data.setdefault("players", {})
        data.setdefault("objects", {})
        return data

    def score(self, session: Session) -> ScoreReport:
        d = self.sessions_root / session.id
        raw = StateRepository(d).load_snapshot(session.turn) or {}
        buildings = [
            building_from_dict(x) for x in raw.get("buildings", {}).values()
        ]
        units = [unit_from_dict(x) for x in raw.get("units", {}).values()]
        sites = [
            ConstructionSite(**x)
            for x in raw.get("construction_sites", {}).values()
        ]
        overrides = self._overrides(session)

        report = ScoreReport(turn=session.turn)

        def _bweight(type_name: str, login: str, object_id: str | None = None) -> int:
            st = _stats.resolve_building_stats(
                type_name, login=login, object_id=object_id, overrides=overrides
            )
            return st.get("score_weight", 0)

        def _uweight(type_name: str, login: str, object_id: str | None = None) -> int:
            st = _stats.resolve_unit_stats(
                type_name, login=login, object_id=object_id, overrides=overrides
            )
            return st.get("score_weight", 0)

        for login, player in session.players.items():
            total = 0
            details: dict = {}
            for b in buildings:
                if b.owner != login:
                    continue
                w = _bweight(b.type, login, b.id)
                total += w
                details[b.type] = details.get(b.type, 0) + 1
            for s in sites:
                if s.owner != login or s.target_kind != "building":
                    continue
                w = _bweight(s.type_name, login)
                total += w
                details[s.type_name] = details.get(s.type_name, 0) + 1
            for u in units:
                if u.owner != login:
                    continue
                w = _uweight(u.type, login, u.id)
                total += w
                details[u.type] = details.get(u.type, 0) + 1
            for s in sites:
                if s.owner != login or s.target_kind != "unit":
                    continue
                w = _uweight(s.type_name, login)
                total += w
                details[s.type_name] = details.get(s.type_name, 0) + 1

            for name, amount in player.resources.items():
                total += _stats.resource_score_weight(name, login=login, overrides=overrides) * amount
                details[name] = amount
            details["total"] = total

            report.players[login] = total
            report.details[login] = details

        return report
    def save_report(self, session: Session, report: ScoreReport) -> None:
        d = self.sessions_root / session.id
        ReportRepository(d).save_raw(
            {
                "turn": report.turn,
                "players": report.players,
                "details": report.details,
            }
        )
