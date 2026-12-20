from pathlib import Path

from domain.game_rules import SessionConfig
from infrastructure.repositories import (
    MapRepository,
    OrdersRepository,
    StateRepository,
)
from infrastructure.serialization import map_from_dict


def _find_player_star(sessions_root: Path, session_id: str, login: str) -> str:
    raw = MapRepository(sessions_root / session_id).load_raw()
    m = map_from_dict(raw)
    for loc in m.locations.values():
        if loc.type == "star" and loc.owner == login:
            return loc.id
    raise AssertionError("player star not found")


def test_full_turn_income_and_construction(services, basic_config):
    sessions = services["session"]
    reg = services["registration"]
    turn = services["turn"]
    root = Path(services["session"].sessions_root)

    sessions.create_session(basic_config)
    reg.register(basic_config.session_id, "alice", "pw")
    star_id = _find_player_star(root, basic_config.session_id, "alice")

    OrdersRepository(root / basic_config.session_id).save_draft(
        1,
        "alice",
        [{"kind": "produce_unit", "location_id": star_id, "unit_type": "scout"}],
    )

    sessions.start_game(basic_config.session_id)
    result = turn.run_turn(basic_config.session_id)
    assert result.turn == 2

    snapshot = StateRepository(root / basic_config.session_id).load_snapshot(2) or {}
    assert snapshot.get("construction_sites") or snapshot.get("units")


def test_city_replaces_hub_on_finish(services, basic_config):
    from infrastructure.repositories import StateRepository

    sessions = services["session"]
    reg = services["registration"]
    turn = services["turn"]
    root = Path(services["session"].sessions_root)

    sessions.create_session(basic_config)
    reg.register(basic_config.session_id, "alice", "pw")
    star_id = _find_player_star(root, basic_config.session_id, "alice")

    s = sessions.load_session(basic_config.session_id)
    s.players["alice"].resources = {"metal": 20, "crystals": 10}
    sessions.save_session(s)

    snapshot = StateRepository(root / basic_config.session_id).load_snapshot(1) or {}
    blds = snapshot.setdefault("buildings", {})
    # убираем стартовый город (иначе хаб с городом нельзя, и город уже есть)
    for bid in [b for b, d in blds.items() if d.get("type") == "city" and d.get("owner") == "alice"]:
        blds.pop(bid, None)
    hub_id = "bld_hub_test"
    blds[hub_id] = {
        "id": hub_id,
        "type": "logistics_hub",
        "owner": "alice",
        "location_id": star_id,
    }
    StateRepository(root / basic_config.session_id).save_snapshot(1, snapshot)

    OrdersRepository(root / basic_config.session_id).save_draft(
        1,
        "alice",
        [{"kind": "build_building", "location_id": star_id, "building_type": "city"}],
    )

    sessions.start_game(basic_config.session_id)
    turn.run_turn(basic_config.session_id)

    snapshot2 = StateRepository(root / basic_config.session_id).load_snapshot(2) or {}
    blds2 = snapshot2.get("buildings", {})
    assert any(b.get("type") == "logistics_hub" for b in blds2.values())

    OrdersRepository(root / basic_config.session_id).save_draft(2, "alice", [])
    turn.run_turn(basic_config.session_id)
    snapshot3 = StateRepository(root / basic_config.session_id).load_snapshot(3) or {}
    blds3 = snapshot3.get("buildings", {})
    assert not any(b.get("type") == "logistics_hub" for b in blds3.values())
    assert any(b.get("type") == "city" for b in blds3.values())


def test_turn_auto_finishes(services):
    sessions = services["session"]
    reg = services["registration"]
    turn = services["turn"]

    cfg = SessionConfig(
        session_id="short",
        map_width=20,
        map_height=20,
        target_location_count=5,
        location_ratios={"star": 0.4, "asteroid_field": 0.3, "crystal_field": 0.3},
        min_distance=1.0,
        seed=1,
        session_turns=1,
    )
    sessions.create_session(cfg)
    reg.register("short", "alice", "pw")
    sessions.start_game("short")
    result = turn.run_turn("short")
    assert result.status.value == "finished"
def test_moves_recorded_and_history_view(services, basic_config):
    from domain.game_rules import GameRules
    from infrastructure.repositories import MovesRepository
    from services.view_service import _build_moves
    from pathlib import Path

    sessions = services["session"]
    reg = services["registration"]
    turn = services["turn"]
    root = Path(sessions.sessions_root)

    sessions.create_session(basic_config)
    reg.register(basic_config.session_id, "alice", "pw")
    sessions.start_game(basic_config.session_id)

    # ход 1: без приказов — просто чтобы создать снапшот/карту
    turn.run_turn(basic_config.session_id)

    # ход 2: перемещаем скаута на соседнюю локацию (если есть в радиусе)
    from infrastructure.repositories import MapRepository, OrdersRepository, StateRepository
    from infrastructure.serialization import map_from_dict
    m = map_from_dict(MapRepository(root / basic_config.session_id).load_raw())
    snap = StateRepository(root / basic_config.session_id).load_snapshot(2) or {}
    units = snap.get("units", {})
    scout = next((u for u in units.values() if u.get("owner") == "alice" and u.get("type") == "scout"), None)
    if scout is None:
        return
    src = m.locations[scout["location_id"]]
    target = None
    for loc in m.locations.values():
        if loc.id == src.id:
            continue
        d = ((src.x - loc.x) ** 2 + (src.y - loc.y) ** 2) ** 0.5
        if d <= 3.0:
            target = loc
            break
    if target is None:
        return
    OrdersRepository(root / basic_config.session_id).save_draft(
        2, "alice",
        [{"kind": "move_unit", "unit_id": scout["id"], "target_location_id": target.id, "route": []}],
    )
    turn.run_turn(basic_config.session_id)
    moves = MovesRepository(root / basic_config.session_id).load(2)
    assert moves is not None
    assert any(mv["unit_id"] == scout["id"] for mv in moves)
