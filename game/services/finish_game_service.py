# services/finish_game_service.py
from __future__ import annotations

from pathlib import Path

from domain.errors import SessionAlreadyArchived, SessionNotFinished
from domain.models import Session, SessionStatus

from services.scoring_service import ScoringService
from services.session_service import SessionService


class FinishGameService:
    """
    Завершает игру: считает очки, пишет final_scores.json,
    переводит статус в finished.
    """

    def __init__(
        self,
        session_service: SessionService,
        scoring_service: ScoringService,
    ):
        self.session_service = session_service
        self.scoring_service = scoring_service

    def finish(self, session_id: str) -> Session:
        session = self.session_service.load_session(session_id)
        if session.status is SessionStatus.ARCHIVED:
            raise SessionAlreadyArchived(session_id)

        report = self.scoring_service.score(session)
        self.scoring_service.save_report(session, report)

        session.status = SessionStatus.FINISHED
        self.session_service.save_session(session)
        return session