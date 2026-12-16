from __future__ import annotations

import base64
import hashlib
import hmac
import json
from dataclasses import dataclass

from fastapi import Cookie, Header, HTTPException, Request

from infrastructure.config import AppConfig


@dataclass
class AuthContext:
    session_id: str
    login: str


def _sign(payload: bytes, secret: str) -> str:
    sig = hmac.new(secret.encode(), payload, hashlib.sha256).digest()
    return base64.urlsafe_b64encode(sig).decode().rstrip("=")


def create_token(session_id: str, login: str, secret: str) -> str:
    payload = json.dumps({"s": session_id, "l": login}, separators=(",", ":")).encode()
    body = base64.urlsafe_b64encode(payload).decode().rstrip("=")
    return f"{body}.{_sign(payload, secret)}"


def parse_token(token: str, secret: str) -> AuthContext | None:
    try:
        body, sig = token.split(".", 1)
    except ValueError:
        return None
    padded = body + "=" * (-len(body) % 4)
    try:
        payload = base64.urlsafe_b64decode(padded.encode())
    except Exception:
        return None
    if not hmac.compare_digest(_sign(payload, secret), sig):
        return None
    try:
        data = json.loads(payload)
    except Exception:
        return None
    return AuthContext(session_id=data.get("s"), login=data.get("l"))


def require_auth(
    request: Request,
    session_token: str | None = Cookie(default=None),
) -> AuthContext:
    if not session_token:
        raise HTTPException(status_code=401, detail="not authenticated")
    config: AppConfig = request.app.state.config
    ctx = parse_token(session_token, config.secret_key)
    if ctx is None:
        raise HTTPException(status_code=401, detail="invalid token")
    return ctx


def require_admin(
    request: Request,
    x_admin_token: str | None = Header(default=None),
) -> None:
    config: AppConfig = request.app.state.config
    if not x_admin_token or x_admin_token != config.admin_token:
        raise HTTPException(status_code=403, detail="admin required")
