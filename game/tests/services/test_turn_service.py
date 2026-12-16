from pathlib import Path

from domain.game_rules import SessionConfig
from domain.models import LocationType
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
        if loc.type is LocationType.STAR and loc.owner == login:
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

    # Проверим, что на карте появился ConstructionSite или юнит
    snapshot = StateRepository(root / basic_config.session_id).load_snapshot(2) or {}
    assert snapshot.get("construction_sites") or snapshot.get("units")


def test_turn_auto_finishes(services):
    sessions = services["session"]
    reg = services["registration"]
    turn = services["turn"]

    cfg = SessionConfig(
        session_id="short",
        map_width=20,
        map_height=20,
        target_location_count=5,
        star_ratio=0.4,
        asteroid_ratio=0.3,
        crystal_ratio=0.3,
        min_distance=1.0,
        seed=1,
        session_turns=1,
    )
    sessions.create_session(cfg)
    reg.register("short", "alice", "pw")
    sessions.start_game("short")
    result = turn.run_turn("short")
    assert result.status.value == "finished"
