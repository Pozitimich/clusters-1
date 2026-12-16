# scripts/admin.py
from __future__ import annotations

import argparse
import json
from pathlib import Path

from domain.game_rules import GameRules, SessionConfig
from infrastructure.config import AppConfig
from infrastructure.repositories import (
    LogRepository,
    MapRepository,
    StateRepository,
)
from infrastructure.serialization import map_from_dict, map_to_dict
from services.archive_service import ArchiveService
from services.finish_game_service import FinishGameService
from services.registration_service import RegistrationService
from services.scoring_service import ScoringService
from services.session_service import SessionService
from services.start_placement_service import StartPlacementService
from services.turn_service import TurnService


def _services():
    cfg = AppConfig.from_env()
    sessions = SessionService(cfg.sessions_root)
    start_placement = StartPlacementService(sessions, cfg.sessions_root)
    registration = RegistrationService(
        session_service=sessions,
        start_placement=start_placement,
    )
    scoring = ScoringService(cfg.sessions_root)
    finish = FinishGameService(sessions, scoring)
    archive = ArchiveService(sessions, cfg.sessions_root)
    turn = TurnService(sessions, cfg.sessions_root)
    return cfg, sessions, registration, scoring, finish, archive, turn


def cmd_create(args):
    _, sessions, *_ = _services()
    cfg = SessionConfig(
        session_id=args.id,
        map_width=args.width,
        map_height=args.height,
        target_location_count=args.locations,
        star_ratio=args.star,
        asteroid_ratio=args.asteroid,
        crystal_ratio=args.crystal,
        min_distance=args.min_distance,
        seed=args.seed,
        session_turns=args.turns,
    )
    session = sessions.create_session(cfg)
    print(json.dumps({"ok": True, "session_id": session.id, "status": session.status.value}))


def cmd_status(args):
    _, sessions, *_ = _services()
    s = sessions.load_session(args.id)
    print(json.dumps({
        "session_id": s.id,
        "status": s.status.value,
        "turn": s.turn,
        "players": [p.login for p in s.players.values()],
        "registration_open": s.registration_open,
        "session_turns": s.config.session_turns,
    }, ensure_ascii=False, indent=2))


def cmd_set_spawn_mode(args):
    _, sessions, *_ = _services()
    s = sessions.load_session(args.id)
    s.config.spawn_mode = args.mode
    sessions.save_session(s)
    # config.json тоже обновить
    from infrastructure.repositories import ConfigRepository
    from infrastructure.serialization_config import config_to_dict
    cfg = AppConfig.from_env()
    ConfigRepository(cfg.sessions_root / args.id).save_raw(config_to_dict(s.config))
    print(json.dumps({"ok": True, "spawn_mode": s.config.spawn_mode}))


def cmd_register(args):
    _, _, registration, *_ = _services()
    p = registration.register(args.id, args.login, args.password)
    print(json.dumps({"ok": True, "login": p.login, "letter": p.letter}))


def cmd_players(args):
    _, sessions, *_ = _services()
    s = sessions.load_session(args.id)
    out = []
    for login, p in s.players.items():
        out.append({
            "login": login,
            "letter": p.letter,
            "metal": p.metal,
            "crystals": p.crystals,
            "eliminated": p.eliminated,
        })
    print(json.dumps({"players": out}, ensure_ascii=False, indent=2))


def cmd_set_registration(args):
    _, sessions, *_ = _services()
    s = sessions.load_session(args.id)
    s.registration_open = args.state == "open"
    sessions.save_session(s)
    print(json.dumps({"ok": True, "registration_open": s.registration_open}))


def cmd_start(args):
    _, sessions, *_ = _services()
    s = sessions.start_game(args.id)
    print(json.dumps({"ok": True, "status": s.status.value}))


def cmd_turn(args):
    _, _, _, _, _, _, turn = _services()
    s = turn.run_turn(args.id)
    print(json.dumps({"ok": True, "turn": s.turn, "status": s.status.value}))


def cmd_finish(args):
    _, _, _, _, finish, _, _ = _services()
    s = finish.finish(args.id)
    print(json.dumps({"ok": True, "status": s.status.value}))


def cmd_archive(args):
    _, _, _, _, _, archive, _ = _services()
    s = archive.archive(args.id)
    print(json.dumps({"ok": True, "status": s.status.value}))


def cmd_logs(args):
    cfg, *_ = _services()
    entries = LogRepository(cfg.sessions_root / args.id).load(args.turn)
    print(json.dumps({"entries": entries}, ensure_ascii=False, indent=2))


def cmd_token(args):
    cfg, sessions, registration, *_ = _services()
    from api.security import create_token
    player = registration.authenticate(args.id, args.login, args.password)
    token = create_token(args.id, player.login, cfg.secret_key)
    print(json.dumps({
        "session_token": token,
        "hint": "Вставь в DevTools → Application → Cookies → http://127.0.0.1:8000 → session_token",
    }, ensure_ascii=False, indent=2))


def _recompute_location_owners(map_repo: MapRepository, buildings: dict) -> None:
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


def cmd_remove_player(args):
    cfg, sessions, *_ = _services()
    session = sessions.load_session(args.id)
    login = args.login
    if login not in session.players:
        print(json.dumps({"ok": False, "error": "player not found"}))
        return

    d = cfg.sessions_root / args.id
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
    sessions.save_session(session)
    state_repo.save_snapshot(session.turn, snapshot)

    map_repo = MapRepository(d)
    _recompute_location_owners(map_repo, buildings)

    print(json.dumps({"ok": True, "removed": login}))


def main():
    p = argparse.ArgumentParser(prog="admin")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("create-session")
    c.add_argument("--id", required=True)
    c.add_argument("--width", type=float, required=True)
    c.add_argument("--height", type=float, required=True)
    c.add_argument("--locations", type=int, required=True)
    c.add_argument("--star", type=float, required=True)
    c.add_argument("--asteroid", type=float, required=True)
    c.add_argument("--crystal", type=float, required=True)
    c.add_argument("--min-distance", type=float, required=True)
    c.add_argument("--seed", type=int)
    c.add_argument("--turns", type=int, default=None)
    c.set_defaults(func=cmd_create)

    st = sub.add_parser("status")
    st.add_argument("id")
    st.set_defaults(func=cmd_status)

    sm = sub.add_parser("set-spawn-mode")
    sm.add_argument("id")
    sm.add_argument("mode", choices=["free", "reserve"])
    sm.set_defaults(func=cmd_set_spawn_mode)

    rg = sub.add_parser("register")
    rg.add_argument("id")
    rg.add_argument("login")
    rg.add_argument("password")
    rg.set_defaults(func=cmd_register)

    pl = sub.add_parser("players")
    pl.add_argument("id")
    pl.set_defaults(func=cmd_players)

    sr = sub.add_parser("set-registration")
    sr.add_argument("id")
    sr.add_argument("state", choices=["open", "close"])
    sr.set_defaults(func=cmd_set_registration)

    for name, fn in [
        ("start", cmd_start),
        ("turn", cmd_turn),
        ("finish", cmd_finish),
        ("archive", cmd_archive),
    ]:
        sp = sub.add_parser(name)
        sp.add_argument("id")
        sp.set_defaults(func=fn)

    lg = sub.add_parser("logs")
    lg.add_argument("id")
    lg.add_argument("--turn", type=int, required=True)
    lg.set_defaults(func=cmd_logs)

    tk = sub.add_parser("token")
    tk.add_argument("id")
    tk.add_argument("login")
    tk.add_argument("password")
    tk.set_defaults(func=cmd_token)

    rp = sub.add_parser("remove-player")
    rp.add_argument("id")
    rp.add_argument("login")
    rp.set_defaults(func=cmd_remove_player)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
