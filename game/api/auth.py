# api/auth.py
from __future__ import annotations

from api.deps import get_config, get_registration_service
from api.security import create_token
from fastapi import APIRouter, Depends, Response
from infrastructure.config import AppConfig
from pydantic import BaseModel
from services.registration_service import RegistrationService

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginRequest(BaseModel):
    session_id: str
    login: str
    password: str


@router.post("/login")
def login(
    body: LoginRequest,
    response: Response,
    registration: RegistrationService = Depends(get_registration_service),
    config: AppConfig = Depends(get_config),
):
    player = registration.authenticate(body.session_id, body.login, body.password)
    token = create_token(body.session_id, player.login, config.secret_key)
    response.set_cookie("session_token", token, httponly=True, samesite="lax")
    return {"ok": True, "letter": player.letter}


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie("session_token")
    return {"ok": True}