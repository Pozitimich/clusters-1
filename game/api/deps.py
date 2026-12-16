# api/deps.py
from __future__ import annotations

from fastapi import Depends, Request

from api.security import AuthContext, require_admin, require_auth
from infrastructure.config import AppConfig
from services.order_validation_service import OrderValidationService
from services.registration_service import RegistrationService
from services.session_service import SessionService
from services.start_placement_service import StartPlacementService
from services.turn_service import TurnService
from services.view_service import ViewService


def get_config(request: Request) -> AppConfig:
    return request.app.state.config


def get_session_service(request: Request) -> SessionService:
    return request.app.state.session_service


def get_registration_service(request: Request) -> RegistrationService:
    return request.app.state.registration_service


def get_view_service(request: Request) -> ViewService:
    return request.app.state.view_service


def get_validation_service(request: Request) -> OrderValidationService:
    return request.app.state.validation_service


def get_turn_service(request: Request) -> TurnService:
    return request.app.state.turn_service


def get_start_placement_service(request: Request) -> StartPlacementService:
    return request.app.state.start_placement_service


def auth_ctx(
    ctx: AuthContext = Depends(require_auth),
) -> AuthContext:
    return ctx


def admin_guard(_: None = Depends(require_admin)) -> None:
    return None