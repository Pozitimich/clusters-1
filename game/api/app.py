# api/app.py
from __future__ import annotations

from pathlib import Path

from api import admin, auth, game, login_page, register
from api.errors import domain_error_handler
from domain.errors import (
    DomainError,
)
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from infrastructure.config import AppConfig
from services.order_validation_service import OrderValidationService
from services.registration_service import RegistrationService
from services.session_service import SessionService
from services.start_placement_service import StartPlacementService
from services.turn_service import TurnService
from services.view_service import ViewService


def create_app(config: AppConfig | None = None) -> FastAPI:
    config = config or AppConfig.from_env()
    app = FastAPI(title="Cosmic Clusters")

    session_service = SessionService(config.sessions_root)
    start_placement = StartPlacementService(session_service, config.sessions_root)
    registration_service = RegistrationService(
        session_service=session_service,
        start_placement=start_placement,
    )
    validation_service = OrderValidationService(session_service, config.sessions_root)
    view_service = ViewService(
        session_service=session_service,
        validation_service=validation_service,
        sessions_root=config.sessions_root,
    )
    turn_service = TurnService(session_service, config.sessions_root)

    app.state.config = config
    app.state.session_service = session_service
    app.state.start_placement_service = start_placement
    app.state.registration_service = registration_service
    app.state.validation_service = validation_service
    app.state.view_service = view_service
    app.state.turn_service = turn_service

    app.add_exception_handler(DomainError, domain_error_handler)

    app.include_router(auth.router)
    app.include_router(register.router)
    app.include_router(game.router)
    app.include_router(admin.router)
    app.include_router(login_page.router)

    static_dir = Path(config.static_dir)
    static_dir.mkdir(parents=True, exist_ok=True)
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    return app
app = create_app()