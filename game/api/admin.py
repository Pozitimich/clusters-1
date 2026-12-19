from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from api.deps import (
    admin_guard,
    get_config,
    get_session_service,
    get_turn_service,
)
from domain.game_rules import GameRules, SessionConfig
from infrastructure.config import AppConfig
from infrastructure.repositories import MapRepository, StateRepository
from infrastructure.serialization import map_from_dict, map_to_dict
from services.archive_service import ArchiveService
from services.finish_game_service import FinishGameService
from services.scoring_service import ScoringService
from services.session_service import SessionService
from services.turn_service import TurnService

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    dependencies=[Depends(admin_guard)],
)


class SessionConfigIn(BaseModel):
    session_id: str
    map_width: float
    map_height: float
    target_location_count: int
    location_ratios: dict[str, float]
    min_distance: float
    seed: int | None = None
    session_turns: int | None = None
    spawn_mode: str = "free"


@router.post("/sessions")
def create_session(
    body: SessionConfigIn,
    session_service: SessionService = Depends(get_session_service),
):
    cfg = SessionConfig(
        session_id=body.session_id,
        map_width=body.map_width,
        map_height=body.map_height,
        target_location_count=body.target_location_count,
        location_ratios=dict(body.location_ratios),
        min_distance=body.min_distance,
        seed=body.seed,
        session_turns=body.session_turns,
        spawn_mode=body.spawn_mode,
    )
    session = session_service.create_session(cfg)
    return {"ok": True, "session_id": session.id, "status": session.status.value}


@router.post("/sessions/{session_id}/start")
def start_game(
    session_id: str,
    session_service: SessionService = Depends(get_session_service),
):
    session = session_service.start_game(session_id)
    return {"ok": True, "status": session.status.value}


@router.post("/sessions/{session_id}/spawn-mode")
def set_spawn_mode(
    session_id: str,
    mode: str,
    session_service: SessionService = Depends(get_session_service),
    config: AppConfig = Depends(get_config),
):
    session = session_service.load_session(session_id)
    if mode not in ("free", "reserve"):
        raise HTTPException(status_code=400, detail="invalid_mode")
    session.config.spawn_mode = mode
    session_service.save_session(session)
    return {"ok": True, "spawn_mode": mode}


@router.post("/sessions/{session_id}/turn")
def run_turn(
    session_id: str,
    turn_service: TurnService = Depends(get_turn_service),
):
    session = turn_service.run_turn(session_id)
    return {"ok": True, "turn": session.turn, "status": session.status.value}


@router.post("/sessions/{session_id}/finish")
def finish_game(
    session_id: str,
    config: AppConfig = Depends(get_config),
    session_service: SessionService = Depends(get_session_service),
):
    scoring = ScoringService(config.sessions_root)
    service = FinishGameService(session_service, scoring)
    session = service.finish(session_id)
    return {"ok": True, "status": session.status.value}


@router.post("/sessions/{session_id}/archive")
def archive_game(
    session_id: str,
    config: AppConfig = Depends(get_config),
    session_service: SessionService = Depends(get_session_service),
):
    service = ArchiveService(session_service, config.sessions_root)
    session = service.archive(session_id)
    return {"ok": True, "status": session.status.value}


@router.get("/sessions/{session_id}/logs")
def get_logs(
    session_id: str,
    turn: int,
    config: AppConfig = Depends(get_config),
):
    from infrastructure.repositories import LogRepository

    entries = LogRepository(config.sessions_root / session_id).load(turn)
    return {"entries": entries}


@router.post("/sessions/{session_id}/players/{login}/remove")
def remove_player(
    session_id: str,
    login: str,
    config: AppConfig = Depends(get_config),
    session_service: SessionService = Depends(get_session_service),
):
    from services.player_removal_service import PlayerRemovalService

    service = PlayerRemovalService(session_service, config.sessions_root)
    if not service.remove(session_id, login):
        raise HTTPException(status_code=404, detail="player_not_found")
    return {"ok": True, "removed": login}


class OverrideIn(BaseModel):
    scope: Literal["all_players", "player", "object"]
    target: str | None = None
    kind: str | None = None
    type_name: str | None = None
    stats: dict = Field(default_factory=dict)


@router.post("/sessions/{session_id}/overrides")
def set_override(
    session_id: str,
    body: OverrideIn,
    config: AppConfig = Depends(get_config),
    session_service: SessionService = Depends(get_session_service),
):
    from services.overrides_service import OverridesService

    service = OverridesService(session_service, config.sessions_root)
    try:
        data = service.set_override(
            session_id, body.scope, body.target, body.stats,
            kind=body.kind, type_name=body.type_name,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"ok": True, "overrides": data}


@router.get("/sessions/{session_id}/overrides")
def get_overrides(
    session_id: str,
    config: AppConfig = Depends(get_config),
    session_service: SessionService = Depends(get_session_service),
):
    from services.overrides_service import OverridesService

    service = OverridesService(session_service, config.sessions_root)
    return {"overrides": service.load(session_id)}


@router.delete("/sessions/{session_id}/overrides")
def clear_override(
    session_id: str,
    scope: Literal["all_players", "player", "object"],
    target: str | None = None,
    kind: str | None = None,
    type_name: str | None = None,
    config: AppConfig = Depends(get_config),
    session_service: SessionService = Depends(get_session_service),
):
    from services.overrides_service import OverridesService

    service = OverridesService(session_service, config.sessions_root)
    data = service.clear_override(
        session_id, scope, target=target, kind=kind, type_name=type_name
    )
    return {"ok": True, "overrides": data}
