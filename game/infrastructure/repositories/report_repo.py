# infrastructure/repositories/report_repo.py
from __future__ import annotations

from pathlib import Path

from infrastructure.repositories.base import JsonFileRepository


class ReportRepository(JsonFileRepository):
    """Хранит reports/final_scores.json."""

    def __init__(self, session_dir: Path):
        super().__init__(session_dir / "reports" / "final_scores.json")