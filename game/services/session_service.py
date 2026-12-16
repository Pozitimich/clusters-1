# services/session_service.py
from __future__ import annotations

import datetime
import shutil
from pathlib import Path

from domain.errors import SessionAlreadyStarted, SessionNotFound
from domain.game_rules import SessionConfig
from domain.map_generator import generate_map
from domain.models import Session, SessionStatus
from infrastructure.repositories import (
    ConfigRepository,
    MapRepository,
    PlayersRepository,
    SessionRepository,
)
from infrastructure.serialization import (
    map_to_dict,
    player_from_dict,
    player_to_dict,
    session_from_dict,
    session_to_dict,
)
from infrastructure.serialization_config import config_from_dict, config_to_dict

from services.scoring_service import ScoringService


class SessionService:
    def __init__(self, sessions_root: Path):
        self.sessions_root = sessions_root

    def _repos(self, session_id: str):
        d = self.sessions_root / session_id
        return (
            SessionRepository(d),
            ConfigRepository(d),
            PlayersRepository(d),
            MapRepository(d),
        )

    def _archive_existing(self, session_id: str) -> None:
        """
        Если директория сессии уже существует — архивируем старую
        (финализируем, если ещё не finished, и переносим в _archive)
        и освобождаем путь для новой.
        """
        d = self.sessions_root / session_id
        if not d.exists():
            return
        try:
            session = self.load_session(session_id)
            if session.status is not SessionStatus.ARCHIVED:
                if session.status is not SessionStatus.FINISHED:
                    scoring = ScoringService(self.sessions_root)
                    report = scoring.score(session)
                    scoring.save_report(session, report)
                session.status = SessionStatus.ARCHIVED
                self.save_session(session)
        except SessionNotFound:
            pass

        archive_root = self.sessions_root / "_archive"
        archive_root.mkdir(exist_ok=True)
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        target = archive_root / f"{session_id}_{ts}"
        shutil.move(str(d), str(target))

    def create_session(self, config: SessionConfig) -> Session:
        self._archive_existing(config.session_id)

        d = self.sessions_root / config.session_id
        d.mkdir(parents=True, exist_ok=True)

        session = Session(
            id=config.session_id,
            status=SessionStatus.ACTIVE,
            turn=1,
            config=config,
            registration_open=True,
        )

        game_map = generate_map(config)

        session_repo, config_repo, players_repo, map_repo = self._repos(config.session_id)
        session_repo.save_raw(session_to_dict(session, config_to_dict))
        config_repo.save_raw(config_to_dict(config))
        players_repo.save_raw({})
        map_repo.save_raw(map_to_dict(game_map))

        return session

    def load_session(self, session_id: str) -> Session:
        session_repo, _, players_repo, _ = self._repos(session_id)
        if not session_repo.exists():
            raise SessionNotFound(session_id)
        raw_players = players_repo.load_raw() or {}
        players = {login: player_from_dict(pd) for login, pd in raw_players.items()}
        return session_from_dict(
            session_repo.load_raw(), config_from_dict, players
        )

    def save_session(self, session: Session) -> None:
        session_repo, _, players_repo, _ = self._repos(session.id)
        session_repo.save_raw(session_to_dict(session, config_to_dict))
        players_repo.save_raw(
            {login: player_to_dict(p) for login, p in session.players.items()}
        )

    def start_game(self, session_id: str) -> Session:
        session = self.load_session(session_id)
        session.registration_open = False
        self.save_session(session)
        return session