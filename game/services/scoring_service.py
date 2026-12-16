# services/scoring_service.py
from __future__ import annotations

from pathlib import Path

from domain.game_rules import GameRules
from domain.models import (
    Building,
    ConstructionSite,
    ScoreReport,
    Session,
    Unit,
)
from infrastructure.repositories import ReportRepository, StateRepository
from infrastructure.serialization import building_from_dict, unit_from_dict


class ScoringService:
    """
    Считает очки по формуле:
    20 * Верфь + 6 * Добытчик + 16 * Разведчик + Металл + 2 * Кристаллы.
    Учитываются и готовые, и строящиеся объекты.
    """

    def __init__(self, sessions_root: Path):
        self.sessions_root = sessions_root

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

        report = ScoreReport(turn=session.turn)

        for login, player in session.players.items():
            shipyards = sum(
                1 for b in buildings
                if b.owner == login and b.type.value == "shipyard"
            ) + sum(
                1 for s in sites
                if s.owner == login and s.target_kind == "building"
                and s.type_name == "shipyard"
            )
            extractors = sum(
                1 for b in buildings
                if b.owner == login and b.type.value == "extractor"
            ) + sum(
                1 for s in sites
                if s.owner == login and s.target_kind == "building"
                and s.type_name == "extractor"
            )
            scouts = sum(
                1 for u in units
                if u.owner == login and u.type.value == "scout"
            ) + sum(
                1 for s in sites
                if s.owner == login and s.target_kind == "unit"
                and s.type_name == "scout"
            )
            metal = player.metal
            crystals = player.crystals

            total = (
                GameRules.SCORE_WEIGHTS["shipyard"] * shipyards
                + GameRules.SCORE_WEIGHTS["extractor"] * extractors
                + GameRules.SCORE_WEIGHTS["scout"] * scouts
                + GameRules.SCORE_WEIGHTS["metal"] * metal
                + GameRules.SCORE_WEIGHTS["crystals"] * crystals
            )

            report.players[login] = total
            report.details[login] = {
                "shipyard": shipyards,
                "extractor": extractors,
                "scout": scouts,
                "metal": metal,
                "crystals": crystals,
                "total": total,
            }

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