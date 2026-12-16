# services/registration_service.py
from __future__ import annotations

from domain.errors import (
    InvalidCredentials,
    LoginAlreadyTaken,
    NoFreeStarAvailable,
    RegistrationClosed,
)
from domain.letter_allocator import PlayerLetterAllocator
from domain.models import Player, SessionStatus
from infrastructure.password import hash_password, verify_password
from services.session_service import SessionService


class RegistrationService:
    """
    Регистрация игрока в сессии.
    В преальфе-1 регистрация идёт только при status == REGISTRATION
    и registration_open == True; при успешной регистрации сразу
    выполняется стартовое размещение.
    """

    def __init__(
        self,
        session_service: SessionService,
        letter_allocator: PlayerLetterAllocator | None = None,
        start_placement=None,
    ):
        self.session_service = session_service
        self.letter_allocator = letter_allocator or PlayerLetterAllocator()
        self.start_placement = start_placement

    def register(self, session_id: str, login: str, password: str) -> Player:
        if not login or any(ch.isspace() for ch in login):
            raise InvalidCredentials("login must be a non-empty string without spaces")
        if not password:
            raise InvalidCredentials("password must be non-empty")

        session = self.session_service.load_session(session_id)

        if not session.registration_open:
            raise RegistrationClosed()

        if login in session.players:
            raise LoginAlreadyTaken(login)

        letter = self.letter_allocator.next_letter(session.used_letters)
        session.used_letters.append(letter)

        player = Player(
            login=login,
            password_hash=hash_password(password),
            letter=letter,
        )
        session.players[login] = player
        self.session_service.save_session(session)

        if self.start_placement is not None:
            try:
                self.start_placement.place_start(session_id, login)
            except NoFreeStarAvailable:
                # Откатываем регистрацию, чтобы не осталось игрока без локации
                del session.players[login]
                session.used_letters.remove(letter)
                self.session_service.save_session(session)
                raise

        return player

    def authenticate(self, session_id: str, login: str, password: str) -> Player:
        session = self.session_service.load_session(session_id)
        player = session.players.get(login)
        if player is None or not verify_password(password, player.password_hash):
            raise InvalidCredentials()
        return player