# api/admin.py
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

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
    star_ratio: float
    asteroid_ratio: float
    crystal_ratio: float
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
        star_ratio=body.star_ratio,
        asteroid_ratio=body.asteroid_ratio,
        crystal_ratio=body.crystal_ratio,
        min_distance=body.min_distance,
        seed=body.seed,
        session_turns=body.session_turns,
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
    from infrastructure.repositories import ConfigRepository
    from infrastructure.serialization_config import config_to_dict
    session = session_service.load_session(session_id)
    if mode not in ("free", "reserve"):
        raise HTTPException(status_code=400, detail="invalid_mode")
    session.config.spawn_mode = mode
    session_service.save_session(session)
    ConfigRepository(config.sessions_root / session_id).save_raw(
        config_to_dict(session.config)
    )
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
    session = session_service.load_session(session_id)
    if login not in session.players:
        raise HTTPException(status_code=404, detail="player_not_found")

    d = config.sessions_root / session_id
    state_repo = StateRepository(d)
    snapshot = state_repo.load_snapshot(session.turn) or {
        "buildings": {},
        "units": {},
        "construction_sites": {},
    }
    units = snapshot.setdefault("units", {})
    buildings = snapshot.setdefault("buildings", {})

    for uid in [uid for uid, u in units.items() if u.get("owner") == login]:
        units.pop(uid, None)
    for b in buildings.values():
        if b.get("owner") == login:
            b["owner"] = None

    session.players.pop(login, None)
    session_service.save_session(session)
    state_repo.save_snapshot(session.turn, snapshot)

    map_repo = MapRepository(d)
    game_map = map_from_dict(map_repo.load_raw())
    for loc in game_map.locations.values():
        shipyards = [
            b for b in buildings.values()
            if b.get("location_id") == loc.id and b.get("type") == "shipyard"
        ]
        if not shipyards:
            loc.owner = None
        else:
            loc.owner = shipyards[0].get("owner")
    map_repo.save_raw(map_to_dict(game_map))

    return {"ok": True, "removed": login}
