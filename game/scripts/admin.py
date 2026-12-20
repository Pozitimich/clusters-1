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
    ratios = {}
    if args.ratios:
        for part in args.ratios.split(","):
            if "=" not in part:
                raise SystemExit(f"bad ratio: {part}")
            k, v = part.split("=", 1)
            ratios[k.strip()] = float(v)
    else:
        from domain import stats as _stats
        for loc_name, loc_stats in _stats.load_defaults().get("locations", {}).items():
            ratios[loc_name] = loc_stats.get("default_ratio", 0.0)
    cfg = SessionConfig(
        session_id=args.id,
        map_width=args.width,
        map_height=args.height,
        target_location_count=args.locations,
        location_ratios=ratios,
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


def cmd_demo(args):
    _, sessions, registration, *_ = _services()
    from domain import stats as _stats

    ratios = {}
    for loc_name, loc_stats in _stats.load_defaults().get("locations", {}).items():
        ratios[loc_name] = loc_stats.get("default_ratio", 0.0)
    cfg = SessionConfig(
        session_id=args.id,
        map_width=20.0,
        map_height=20.0,
        target_location_count=30,
        location_ratios=ratios,
        min_distance=1.0,
        seed=42,
        session_turns=None,
    )
    session = sessions.create_session(cfg)
    player = registration.register(session.id, "bob", "pw")
    print(json.dumps({
        "ok": True,
        "session_id": session.id,
        "login": "bob",
        "password": "pw",
        "letter": player.letter,
    }))


def cmd_set_spawn_mode(args):
    _, sessions, *_ = _services()
    s = sessions.load_session(args.id)
    s.config.spawn_mode = args.mode
    sessions.save_session(s)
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
            "resources": dict(p.resources),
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


def cmd_remove_player(args):
    cfg, sessions, *_ = _services()
    from services.player_removal_service import PlayerRemovalService

    service = PlayerRemovalService(sessions, cfg.sessions_root)
    if not service.remove(args.id, args.login):
        print(json.dumps({"ok": False, "error": "player not found"}))
        return
    print(json.dumps({"ok": True, "removed": args.login}))


def cmd_set_override(args):
    cfg, sessions, *_ = _services()
    from services.overrides_service import OverridesService

    service = OverridesService(sessions, cfg.sessions_root)
    stats = json.loads(args.stats) if args.stats else {}
    data = service.set_override(
        args.id, args.scope, args.target, stats,
        kind=args.kind, type_name=args.type_name,
    )
    print(json.dumps({"ok": True, "overrides": data}, ensure_ascii=False, indent=2))


def cmd_show_overrides(args):
    cfg, sessions, *_ = _services()
    from services.overrides_service import OverridesService

    service = OverridesService(sessions, cfg.sessions_root)
    data = service.load(args.id)
    print(json.dumps({"overrides": data}, ensure_ascii=False, indent=2))


def cmd_clear_override(args):
    cfg, sessions, *_ = _services()
    from services.overrides_service import OverridesService

    service = OverridesService(sessions, cfg.sessions_root)
    data = service.clear_override(
        args.id, args.scope, target=args.target,
        kind=args.kind, type_name=args.type_name,
    )
    print(json.dumps({"ok": True, "overrides": data}, ensure_ascii=False, indent=2))


def main():
    p = argparse.ArgumentParser(prog="admin")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("create-session")
    c.add_argument("--id", required=True)
    c.add_argument("--width", type=float, required=True)
    c.add_argument("--height", type=float, required=True)
    c.add_argument("--locations", type=int, required=True)
    c.add_argument("--ratios", default=None,
                   help="comma-separated name=ratio (по умолчанию — из defaults.json)")
    c.add_argument("--min-distance", type=float, required=True)
    c.add_argument("--seed", type=int)
    c.add_argument("--turns", type=int, default=None)
    c.set_defaults(func=cmd_create)

    dm = sub.add_parser("demo")
    dm.add_argument("--id", default="demo")
    dm.set_defaults(func=cmd_demo)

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

    so = sub.add_parser("set-override")
    so.add_argument("id")
    so.add_argument("scope", choices=["all_players", "player", "object"])
    so.add_argument("--target", default=None)
    so.add_argument("--kind", default=None)
    so.add_argument("--type-name", default=None)
    so.add_argument("--stats", default="{}")
    so.set_defaults(func=cmd_set_override)

    sh = sub.add_parser("show-overrides")
    sh.add_argument("id")
    sh.set_defaults(func=cmd_show_overrides)

    co = sub.add_parser("clear-override")
    co.add_argument("id")
    co.add_argument("scope", choices=["all_players", "player", "object"])
    co.add_argument("--target", default=None)
    co.add_argument("--kind", default=None)
    co.add_argument("--type-name", default=None)
    co.set_defaults(func=cmd_clear_override)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
