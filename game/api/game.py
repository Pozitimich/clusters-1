# api/game.py
from __future__ import annotations

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel

from api.deps import (
    auth_ctx,
    get_config,
    get_session_service,
    get_validation_service,
    get_view_service,
)
from api.security import AuthContext, parse_token
from domain.models import (
    BattleAction,
    BuildBuildingAction,
    BuildingType,
    CancelConstructionAction,
    MoveUnitAction,
    ProduceUnitAction,
    SessionStatus,
    UnitType,
)
from infrastructure.config import AppConfig
from infrastructure.repositories import OrdersRepository
from rendering.page import render_page
from services.order_validation_service import OrderValidationService
from services.session_service import SessionService
from services.view_service import ViewService

router = APIRouter(prefix="/game", tags=["game"])


def _ensure_playable(session_id: str, session_service: SessionService):
    session = session_service.load_session(session_id)
    if session.status in (SessionStatus.FINISHED, SessionStatus.ARCHIVED):
        raise HTTPException(status_code=403, detail="session_finished")
    return session


@router.get("/{session_id}", response_class=HTMLResponse)
def game_page(
    session_id: str,
    request: Request,
    session_token: str | None = Cookie(default=None),
    session_service: SessionService = Depends(get_session_service),
    view_service: ViewService = Depends(get_view_service),
):
    config: AppConfig = request.app.state.config
    ctx = parse_token(session_token, config.secret_key) if session_token else None
    if ctx is None or ctx.session_id != session_id:
        return RedirectResponse(url="/login", status_code=302)
    _ensure_playable(session_id, session_service)
    view = view_service.build_view(session_id, ctx.login)
    return HTMLResponse(render_page(view))


@router.get("/{session_id}/view")
def game_view(
    session_id: str,
    ctx: AuthContext = Depends(auth_ctx),
    session_service: SessionService = Depends(get_session_service),
    view_service: ViewService = Depends(get_view_service),
):
    if ctx.session_id != session_id:
        raise HTTPException(status_code=403, detail="forbidden")
    _ensure_playable(session_id, session_service)
    view = view_service.build_view(session_id, ctx.login)
    return view.to_dict()


class DraftActionIn(BaseModel):
    kind: str
    location_id: str | None = None
    building_type: str | None = None
    unit_type: str | None = None
    unit_id: str | None = None
    target_location_id: str | None = None
    target_login: str | None = None
    construction_site_id: str | None = None


class DraftIn(BaseModel):
    actions: list[DraftActionIn]


@router.get("/{session_id}/draft")
def get_draft(
    session_id: str,
    ctx: AuthContext = Depends(auth_ctx),
    config: AppConfig = Depends(get_config),
    session_service: SessionService = Depends(get_session_service),
):
    if ctx.session_id != session_id:
        raise HTTPException(status_code=403, detail="forbidden")
    session = _ensure_playable(session_id, session_service)
    raw = OrdersRepository(config.sessions_root / session_id).load_draft(
        session.turn, ctx.login
    )
    return {"actions": raw or []}


@router.post("/{session_id}/draft")
def save_draft(
    session_id: str,
    body: DraftIn,
    request: Request,
    ctx: AuthContext = Depends(auth_ctx),
    config: AppConfig = Depends(get_config),
    session_service: SessionService = Depends(get_session_service),
    validation_service: OrderValidationService = Depends(get_validation_service),
):
    if ctx.session_id != session_id:
        raise HTTPException(status_code=403, detail="forbidden")
    session = _ensure_playable(session_id, session_service)
    raw_actions = [a.model_dump() for a in body.actions]
    OrdersRepository(config.sessions_root / session_id).save_draft(
        session.turn, ctx.login, raw_actions
    )
    actions = _parse_actions(raw_actions)
    result = validation_service.validate(
        session_id, ctx.login, actions, build_available=False
    )

    # Автоматический ход, если все игроки прислали черновики
    turn_service = request.app.state.turn_service
    try:
        turn_service.try_auto_turn(session_id)
    except Exception:
        # не ломаем ответ клиенту из-за ошибки автохода
        pass

    session_after = session_service.load_session(session_id)
    return {
        "ok": True,
        "turn": session_after.turn,
        "status": session_after.status.value,
        "projection": {
            "metal": {
                "current": result.projection.current_metal,
                "income": result.projection.income_metal,
                "spent": result.projection.spent_metal,
                "expected": result.projection.expected_metal,
            },
            "crystals": {
                "current": result.projection.current_crystals,
                "income": result.projection.income_crystals,
                "spent": result.projection.spent_crystals,
                "expected": result.projection.expected_crystals,
            },
        },
        "action_results": [
            {"index": r.index, "available": r.available, "reason": r.reason}
            for r in result.action_results
        ],
    }


def _parse_actions(raw: list[dict]) -> list:
    result = []
    for d in raw:
        kind = d.get("kind")
        if kind == "build_building":
            result.append(
                BuildBuildingAction(
                    location_id=d["location_id"],
                    building_type=BuildingType(d["building_type"]),
                )
            )
        elif kind == "produce_unit":
            result.append(
                ProduceUnitAction(
                    location_id=d["location_id"],
                    unit_type=UnitType(d["unit_type"]),
                )
            )
        elif kind == "move_unit":
            result.append(
                MoveUnitAction(
                    unit_id=d["unit_id"],
                    target_location_id=d["target_location_id"],
                )
            )
        elif kind == "cancel_construction":
            result.append(
                CancelConstructionAction(
                    construction_site_id=d["construction_site_id"],
                )
            )
        elif kind == "battle":
            result.append(BattleAction(location_id=d["location_id"], target_login=d.get("target_login")))
    return result
