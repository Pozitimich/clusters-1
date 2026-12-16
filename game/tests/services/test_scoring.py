from domain.models import (
    Building,
    BuildingType,
    ConstructionSite,
    ScoreReport,
    Session,
    SessionStatus,
    Unit,
    UnitType,
)
from services.scoring_service import ScoringService
from services.session_service import SessionService


def test_score_counts_buildings_units_resources(tmp_sessions_root, basic_config):
    from domain.game_rules import GameRules
    from infrastructure.repositories import StateRepository

    sessions = SessionService(tmp_sessions_root)
    session = sessions.create_session(basic_config)
    session.players["alice"] = __import__("domain.models", fromlist=["Player"]).Player(
        login="alice", password_hash="x", letter="A", metal=10, crystals=3
    )
    sessions.save_session(session)

    StateRepository(tmp_sessions_root / basic_config.session_id).save_snapshot(
        1,
        {
            "buildings": {
                "bld_001": {"id": "bld_001", "type": "shipyard", "owner": "alice", "location_id": "star_001"},
                "bld_002": {"id": "bld_002", "type": "extractor", "owner": "alice", "location_id": "ast_001"},
            },
            "units": {
                "u1": {"id": "u1", "type": "scout", "owner": "alice", "location_id": "star_001"},
            },
            "construction_sites": {
                "cs1": {
                    "id": "cs1", "owner": "alice", "target_kind": "unit",
                    "type_name": "scout", "location_id": "star_001",
                    "turns_left": 1, "started_turn": 1,
                }
            },
        },
    )

    scoring = ScoringService(tmp_sessions_root)
    report = scoring.score(session)
    details = report.details["alice"]
    expected = (
        GameRules.SCORE_WEIGHTS["shipyard"] * 1
        + GameRules.SCORE_WEIGHTS["extractor"] * 1
        + GameRules.SCORE_WEIGHTS["scout"] * 2  # готовый + строящийся
        + GameRules.SCORE_WEIGHTS["metal"] * 10
        + GameRules.SCORE_WEIGHTS["crystals"] * 3
    )
    assert details["total"] == expected
