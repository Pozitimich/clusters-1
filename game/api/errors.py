# api/errors.py
from __future__ import annotations

from domain.errors import (
    InvalidCredentials,
    InvalidSessionConfig,
    LoginAlreadyTaken,
    MapGenerationError,
    NoFreeLetterAvailable,
    NoFreeStarAvailable,
    RegistrationClosed,
    SessionAlreadyArchived,
    SessionAlreadyStarted,
    SessionFinished,
    SessionNotFound,
    SessionNotFinished,
    StorageError,
)
from fastapi import Request
from fastapi.responses import JSONResponse

_ERROR_MAP = {
    RegistrationClosed: (403, "registration_closed"),
    LoginAlreadyTaken: (409, "login_already_taken"),
    NoFreeLetterAvailable: (409, "no_free_letter"),
    NoFreeStarAvailable: (409, "no_free_star"),
    SessionAlreadyStarted: (409, "session_already_started"),
    SessionFinished: (403, "session_finished"),
    SessionNotFinished: (409, "session_not_finished"),
    SessionAlreadyArchived: (409, "session_already_archived"),
    InvalidCredentials: (401, "invalid_credentials"),
    SessionNotFound: (404, "session_not_found"),
    InvalidSessionConfig: (400, "invalid_session_config"),
    MapGenerationError: (500, "map_generation_error"),
    StorageError: (500, "storage_error"),
}


async def domain_error_handler(request: Request, exc: Exception) -> JSONResponse:
    status, code = _ERROR_MAP.get(type(exc), (500, "domain_error"))
    return JSONResponse(
        status_code=status,
        content={"error": {"code": code, "message": str(exc)}},
    )