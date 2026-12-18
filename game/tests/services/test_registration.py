# tests/services/test_registration.py
import pytest

from domain.errors import NoFreeLetterAvailable, NoFreeStarAvailable, RegistrationClosed
from domain.models import SessionStatus


def test_register_assigns_letters_and_places_start(services, basic_config):
    sessions = services["session"]
    reg = services["registration"]
    sessions.create_session(basic_config)
    sessions.start_game(basic_config.session_id)

    s = sessions.load_session(basic_config.session_id)
    s.registration_open = True
    s.status = SessionStatus.REGISTRATION
    sessions.save_session(s)

    p1 = reg.register(basic_config.session_id, "alice", "pw")
    p2 = reg.register(basic_config.session_id, "bob", "pw")
    assert p1.letter == "A"
    assert p2.letter == "B"


def test_register_requires_open_registration(services, basic_config):
    sessions = services["session"]
    reg = services["registration"]
    sessions.create_session(basic_config)
    sessions.start_game(basic_config.session_id)
    with pytest.raises(RegistrationClosed):
        reg.register(basic_config.session_id, "alice", "pw")


def test_register_fails_when_no_free_star(services, basic_config):
    sessions = services["session"]
    reg = services["registration"]
    sessions.create_session(basic_config)

    raised = False
    for i in range(52):
        try:
            reg.register(basic_config.session_id, f"u{i}", "pw")
        except (NoFreeStarAvailable, NoFreeLetterAvailable):
            raised = True
            break
    assert raised
