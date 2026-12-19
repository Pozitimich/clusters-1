from __future__ import annotations

from pathlib import Path

import pytest
from api.app import create_app
from domain.game_rules import GameRules, SessionConfig
from fastapi.testclient import TestClient
from infrastructure.config import AppConfig
from services.order_validation_service import OrderValidationService
from services.registration_service import RegistrationService
from services.session_service import SessionService
from services.start_placement_service import StartPlacementService
from services.turn_service import TurnService
from services.view_service import ViewService


@pytest.fixture
def tmp_sessions_root(tmp_path: Path) -> Path:
    root = tmp_path / "sessions"
    root.mkdir()
    return root


@pytest.fixture
def app_config(tmp_sessions_root: Path, tmp_path: Path) -> AppConfig:
    static = tmp_path / "static"
    static.mkdir()
    return AppConfig(
        sessions_root=tmp_sessions_root,
        secret_key="test-secret",
        admin_token="test-admin",
        static_dir=static,
    )


@pytest.fixture
def client(app_config: AppConfig) -> TestClient:
    app = create_app(app_config)
    return TestClient(app)


@pytest.fixture
def services(tmp_sessions_root: Path):
    session_service = SessionService(tmp_sessions_root)
    start_placement = StartPlacementService(session_service, tmp_sessions_root)
    registration = RegistrationService(
        session_service=session_service,
        start_placement=start_placement,
    )
    validation = OrderValidationService(session_service, tmp_sessions_root)
    view = ViewService(
        session_service=session_service,
        validation_service=validation,
        sessions_root=tmp_sessions_root,
    )
    turn = TurnService(session_service, tmp_sessions_root)
    return {
        "session": session_service,
        "start_placement": start_placement,
        "registration": registration,
        "validation": validation,
        "view": view,
        "turn": turn,
    }


@pytest.fixture
def basic_config() -> SessionConfig:
    return SessionConfig(
        session_id="s1",
        map_width=20.0,
        map_height=20.0,
        target_location_count=10,
        location_ratios={"star": 0.4, "asteroid_field": 0.3, "crystal_field": 0.3},
        min_distance=1.0,
        seed=42,
        session_turns=GameRules.SESSION_TURNS,
    )
