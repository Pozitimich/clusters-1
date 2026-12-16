# api/register.py
from __future__ import annotations

from api.deps import get_registration_service
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from services.registration_service import RegistrationService

router = APIRouter(tags=["registration"])


class RegisterRequest(BaseModel):
    session_id: str
    login: str
    password: str


@router.post("/register")
def register(
    body: RegisterRequest,
    registration: RegistrationService = Depends(get_registration_service),
):
    player = registration.register(body.session_id, body.login, body.password)
    return {"ok": True, "letter": player.letter}