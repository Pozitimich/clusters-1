from domain import stats as _stats
from domain.models import Player
from services.scoring_service import ScoringService
from services.session_service import SessionService


def test_score_counts_buildings_units_resources(tmp_sessions_root, basic_config):
    from infrastructure.repositories import StateRepository

    sessions = SessionService(tmp_sessions_root)
    session = sessions.create_session(basic_config)
    session.players["alice"] = Player(
        login="alice",
        password_hash="x",
        letter="A",
        resources={"metal": 10, "crystals": 3},
    )
    sessions.save_session(session)

    StateRepository(tmp_sessions_root / basic_config.session_id).save_snapshot(
        1,
        {
            "buildings": {
                "bld_001": {"id": "bld_001", "type": "shipyard", "owner": "alice", "location_id": "star_001"},
                "bld_002": {"id": "bld_002", "type": "extractor", "owner": "alice", "location_id": "ast_001"},
                "bld_003": {"id": "bld_003", "type": "city", "owner": "alice", "location_id": "star_001"},
                "bld_004": {"id": "bld_004", "type": "gate", "owner": "alice", "location_id": "star_001"},
                "bld_005": {"id": "bld_005", "type": "logistics_hub", "owner": "alice", "location_id": "ast_001"},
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
        _stats.building_stats("city")["score_weight"] * 1
        + _stats.building_stats("shipyard")["score_weight"] * 1
        + _stats.building_stats("extractor")["score_weight"] * 1
        + _stats.building_stats("gate")["score_weight"] * 1
        + _stats.building_stats("logistics_hub")["score_weight"] * 1
        + _stats.unit_stats("scout")["score_weight"] * 2
        + _stats.resource_score_weight("metal") * 10
        + _stats.resource_score_weight("crystals") * 3
    )
    assert details["total"] == expected
