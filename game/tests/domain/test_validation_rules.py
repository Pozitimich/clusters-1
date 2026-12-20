from __future__ import annotations

from domain import stats as _stats
from domain.models import (
    BuildBuildingAction,
    Building,
    GameMap,
    Location,
    ProduceUnitAction,
    Unit,
)
from domain.validation_rules import (
    check_build_building,
    check_produce_unit,
)


def _star_with_owner(owner="alice"):
    loc = Location(id="star_001", type="star", x=0, y=0, owner=owner)
    return GameMap(width=10, height=10, locations={"star_001": loc})


def test_build_requires_either_building_or_dominant_units():
    m = _star_with_owner()
    act = BuildBuildingAction(
        location_id="star_001", building_type="city"
    )
    assert check_build_building("alice", act, m, [], []) is not None


def test_build_allowed_with_existing_building():
    m = _star_with_owner()
    b = Building(
        id="bld_001",
        type="extractor",
        owner="alice",
        location_id="star_001",
    )
    worker = Unit(id="u_worker", type="worker", owner="alice", location_id="star_001")
    act = BuildBuildingAction(
        location_id="star_001", building_type="city"
    )
    assert check_build_building("alice", act, m, [b], [worker]) is None


def test_build_allowed_with_dominant_friendly_units():
    m = _star_with_owner()
    u1 = Unit(id="u1", type="scout", owner="alice", location_id="star_001")
    u2 = Unit(id="u2", type="scout", owner="alice", location_id="star_001")
    worker = Unit(id="u_worker", type="worker", owner="alice", location_id="star_001")
    enemy = Unit(id="u3", type="scout", owner="bob", location_id="star_001")
    act = BuildBuildingAction(
        location_id="star_001", building_type="city"
    )
    assert check_build_building("alice", act, m, [], [u1, u2, worker, enemy]) is None


def test_build_not_allowed_when_enemy_outnumbers():
    m = _star_with_owner()
    u1 = Unit(id="u1", type="scout", owner="alice", location_id="star_001")
    e1 = Unit(id="e1", type="scout", owner="bob", location_id="star_001")
    e2 = Unit(id="e2", type="scout", owner="bob", location_id="star_001")
    act = BuildBuildingAction(
        location_id="star_001", building_type="city"
    )
    assert check_build_building("alice", act, m, [], [u1, e1, e2]) is not None


def test_shipyard_requires_city():
    m = _star_with_owner()
    b = Building(
        id="bld_001",
        type="extractor",
        owner="alice",
        location_id="star_001",
    )
    act = BuildBuildingAction(
        location_id="star_001", building_type="shipyard"
    )
    assert check_build_building("alice", act, m, [b], []) is not None


def test_shipyard_allowed_with_city():
    m = _star_with_owner()
    city = Building(
        id="bld_city",
        type="city",
        owner="alice",
        location_id="star_001",
    )
    act = BuildBuildingAction(
        location_id="star_001", building_type="shipyard"
    )
    assert check_build_building("alice", act, m, [city], []) is None


def test_produce_requires_own_shipyard():
    m = _star_with_owner()
    act = ProduceUnitAction(
        location_id="star_001", unit_type="scout"
    )
    assert check_produce_unit("alice", act, m, [], []) is not None
    shipyard = Building(
        id="bld_001",
        type="shipyard",
        owner="alice",
        location_id="star_001",
    )
    assert check_produce_unit("alice", act, m, [shipyard], []) is None


def test_long_move_requires_route():
    from domain.models import Location, Unit, MoveUnitAction
    from domain.validation_rules import check_move_unit

    locs = {
        "loc_a": Location(id="loc_a", type="star", x=0, y=0),
        "loc_b": Location(id="loc_b", type="star", x=10, y=0),
    }
    m = GameMap(width=20, height=20, locations=locs)
    u = Unit(id="u1", type="scout", owner="alice", location_id="loc_a")
    act = MoveUnitAction(unit_id="u1", target_location_id="loc_b")
    assert check_move_unit("alice", act, m, [u], set()) is not None


def test_long_move_with_valid_route():
    from domain.models import Location, Unit, MoveUnitAction
    from domain.validation_rules import check_move_unit

    locs = {
        "loc_a": Location(id="loc_a", type="star", x=0, y=0),
        "loc_m": Location(id="loc_m", type="star", x=2, y=0),
        "loc_b": Location(id="loc_b", type="star", x=4, y=0),
    }
    m = GameMap(width=20, height=20, locations=locs)
    u = Unit(id="u1", type="scout", owner="alice", location_id="loc_a")
    act = MoveUnitAction(
        unit_id="u1", target_location_id="loc_b", route=["loc_m", "loc_b"]
    )
    assert check_move_unit("alice", act, m, [u], set()) is None


def test_long_move_with_invalid_route_step():
    from domain.models import Location, Unit, MoveUnitAction
    from domain.validation_rules import check_move_unit

    locs = {
        "loc_a": Location(id="loc_a", type="star", x=0, y=0),
        "loc_b": Location(id="loc_b", type="star", x=10, y=0),
    }
    m = GameMap(width=20, height=20, locations=locs)
    u = Unit(id="u1", type="scout", owner="alice", location_id="loc_a")
    act = MoveUnitAction(
        unit_id="u1", target_location_id="loc_b", route=["loc_b"]
    )
    assert check_move_unit("alice", act, m, [u], set()) is not None


def test_city_allowed_with_hub():
    m = _star_with_owner()
    hub = Building(
        id="bld_hub",
        type="logistics_hub",
        owner="alice",
        location_id="star_001",
    )
    worker = Unit(id="u_worker", type="worker", owner="alice", location_id="star_001")
    act = BuildBuildingAction(
        location_id="star_001", building_type="city"
    )
    assert check_build_building("alice", act, m, [hub], [worker]) is None


def test_hub_not_allowed_with_city_under_construction():
    from domain.models import ConstructionSite
    m = _star_with_owner()
    city_site = ConstructionSite(
        id="cs_city",
        owner="alice",
        target_kind="building",
        type_name="city",
        location_id="star_001",
        turns_left=2,
        started_turn=1,
    )
    act = BuildBuildingAction(
        location_id="star_001", building_type="logistics_hub"
    )
    # хаб нельзя строить, если город уже есть или строится (not_with)
    assert check_build_building(
        "alice", act, m, [], [], construction_sites=[city_site]
    ) is not None
def test_battle_single_enemy_checks_power_without_target_login():
    from domain.models import BattleAction, Location, Unit
    from domain.validation_rules import check_battle
    loc = Location(id="loc1", type="star", x=0, y=0)
    m = GameMap(width=10, height=10, locations={"loc1": loc})
    own = Unit(id="u1", type="scout", owner="alice", location_id="loc1")
    enemy1 = Unit(id="e1", type="scout", owner="bob", location_id="loc1")
    enemy2 = Unit(id="e2", type="scout", owner="bob", location_id="loc1")
    act = BattleAction(location_id="loc1")
    assert check_battle("alice", act, m, [], [own, enemy1, enemy2]) is not None
def test_logistics_zone_build_tag_allows_without_own_object():
    from domain.models import BuildBuildingAction, Building, Location
    from domain.validation_rules import check_build_building
    loc = Location(id="ast_001", type="asteroid_field", x=0, y=0)
    star = Location(id="star_001", type="star", x=1, y=0)
    m = GameMap(width=10, height=10, locations={"ast_001": loc, "star_001": star})
    city = Building(id="b_city", type="city", owner="alice", location_id="star_001")
    gate = Building(id="b_gate", type="gate", owner="alice", location_id="star_001")
    act = BuildBuildingAction(location_id="ast_001", building_type="logistics_hub")
    assert check_build_building("alice", act, m, [city, gate], []) is None
def test_min_builder_level_blocks_step():
    from domain.models import Building, ConstructionSite, Location, Unit
    from services.session_service import SessionService
    from services.turn_service import TurnService, _State
    from domain.models import Player
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        sessions = SessionService(root)
        sessions.create_session(
            type("Cfg", (), {
                "session_id": "s", "map_width": 10.0, "map_height": 10.0,
                "target_location_count": 1,
                "location_ratios": {"star": 1.0},
                "min_distance": 1.0, "seed": 1, "session_turns": None,
                "spawn_mode": "free",
            })()
        )
        session = sessions.load_session("s")
        session.players["alice"] = Player(
            login="alice", password_hash="x", letter="A",
            resources={"metal": 0, "crystals": 0},
        )
        sessions.save_session(session)
        turn = TurnService(sessions, root)
        state = _State(buildings={}, units={}, construction_sites={
            "cs_001": ConstructionSite(
                id="cs_001", owner="alice", target_kind="building",
                type_name="city", location_id="star_001",
                turns_left=2, started_turn=1,
                min_builder_level=2,
            )
        })
        turn._advance_building_sites(session, state, overrides={})
        assert state.construction_sites["cs_001"].turns_left == 2
def test_demolish_refund_on_replacement():
    from domain.models import Building, ConstructionSite, Location, Player, Unit
    from services.session_service import SessionService
    from services.turn_service import TurnService, _State
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        sessions = SessionService(root)
        sessions.create_session(
            type("Cfg", (), {
                "session_id": "s", "map_width": 10.0, "map_height": 10.0,
                "target_location_count": 1,
                "location_ratios": {"star": 1.0},
                "min_distance": 1.0, "seed": 1, "session_turns": None,
                "spawn_mode": "free",
            })()
        )
        session = sessions.load_session("s")
        session.players["alice"] = Player(
            login="alice", password_hash="x", letter="A",
            resources={"metal": 0, "crystals": 0},
        )
        sessions.save_session(session)
        turn = TurnService(sessions, root)
        hub = Building(id="b_hub", type="logistics_hub", owner="alice", location_id="star_001")
        state = _State(
            buildings={"b_hub": hub},
            units={"u_worker": Unit(id="u_worker", type="worker", owner="alice", location_id="star_001")},
            construction_sites={
                "cs_001": ConstructionSite(
                    id="cs_001", owner="alice", target_kind="building",
                    type_name="city", location_id="star_001",
                    turns_left=1, started_turn=1,
                    replace_types=["logistics_hub"],
                    min_builder_level=2,
                )
            },
        )
        turn._advance_building_sites(session, state, overrides={})
        assert "b_hub" not in state.buildings
        assert session.players["alice"].resources.get("metal", 0) >= 1
def test_demolish_requires_owner():
    from domain.models import Building, DemolishAction
    from domain.validation_rules import check_demolish
    hub = Building(id="b_hub", type="logistics_hub", owner="bob", location_id="star_001")
    act = DemolishAction(target_kind="building", target_id="b_hub")
    assert check_demolish("alice", act, [hub], []) is not None
    assert check_demolish("bob", act, [hub], []) is None
def test_demolish_building_returns_refund():
    from domain.models import Building, DemolishAction, Player
    from infrastructure.repositories import LogRepository
    from services.session_service import SessionService
    from services.turn_service import TurnService, _State
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        sessions = SessionService(root)
        sessions.create_session(
            type("Cfg", (), {
                "session_id": "s", "map_width": 10.0, "map_height": 10.0,
                "target_location_count": 1,
                "location_ratios": {"star": 1.0},
                "min_distance": 1.0, "seed": 1, "session_turns": None,
                "spawn_mode": "free",
            })()
        )
        session = sessions.load_session("s")
        session.players["alice"] = Player(
            login="alice", password_hash="x", letter="A",
            resources={"metal": 0, "crystals": 0},
        )
        sessions.save_session(session)
        turn = TurnService(sessions, root)
        hub = Building(id="b_hub", type="logistics_hub", owner="alice", location_id="star_001")
        state = _State(buildings={"b_hub": hub}, units={}, construction_sites={})
        drafts = {"alice": [DemolishAction(target_kind="building", target_id="b_hub")]}
        log_repo = LogRepository(root / "s")
        turn._construction_phase(session, state, None, drafts, log_repo, overrides={})
        assert "b_hub" not in state.buildings
        assert session.players["alice"].resources.get("metal", 0) >= 1
def test_worker_can_advance_city_scout_cannot():
    from domain.models import ConstructionSite, Player, Unit
    from services.session_service import SessionService
    from services.turn_service import TurnService, _State
    import tempfile
    from pathlib import Path

    def _run(units):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            sessions = SessionService(root)
            sessions.create_session(
                type("Cfg", (), {
                    "session_id": "s", "map_width": 10.0, "map_height": 10.0,
                    "target_location_count": 1,
                    "location_ratios": {"star": 1.0},
                    "min_distance": 1.0, "seed": 1, "session_turns": None,
                    "spawn_mode": "free",
                })()
            )
            session = sessions.load_session("s")
            session.players["alice"] = Player(
                login="alice", password_hash="x", letter="A",
                resources={"metal": 0, "crystals": 0},
            )
            sessions.save_session(session)
            turn = TurnService(sessions, root)
            state = _State(buildings={}, units=units, construction_sites={
                "cs_001": ConstructionSite(
                    id="cs_001", owner="alice", target_kind="building",
                    type_name="city", location_id="star_001",
                    turns_left=2, started_turn=1,
                    min_builder_level=2,
                )
            })
            turn._advance_building_sites(session, state, overrides={})
            return state.construction_sites["cs_001"].turns_left

    scout = {"u_scout": Unit(id="u_scout", type="scout", owner="alice", location_id="star_001")}
    worker = {"u_worker": Unit(id="u_worker", type="worker", owner="alice", location_id="star_001")}
    assert _run(scout) == 2
    assert _run({**scout, **worker}) == 1
def test_build_option_logistics_zone_priority():
    from domain.models import BuildBuildingAction, Building, Location
    from domain.validation_rules import select_build_option
    star = Location(id="star_001", type="star", x=0, y=0, owner="alice")
    ast = Location(id="ast_001", type="asteroid_field", x=1, y=0)
    m = GameMap(width=10, height=10, locations={"star_001": star, "ast_001": ast})
    city = Building(id="b_city", type="city", owner="alice", location_id="star_001")
    gate = Building(id="b_gate", type="gate", owner="alice", location_id="star_001")
    idx0 = select_build_option(
        "alice", "logistics_hub", "ast_001", m, [city, gate], [], overrides={},
        option_index=0,
    )
    idx1 = select_build_option(
        "alice", "logistics_hub", "ast_001", m, [city, gate], [], overrides={},
        option_index=1,
    )
    assert idx0 is None
    assert idx1 == 1
def test_city_option_requires_replace_when_hub_present():
    from domain.models import BuildBuildingAction, Building, Location, Unit
    from domain.validation_rules import select_build_option, check_build_building
    star = Location(id="star_001", type="star", x=0, y=0, owner="alice")
    m = GameMap(width=10, height=10, locations={"star_001": star})
    hub = Building(id="b_hub", type="logistics_hub", owner="alice", location_id="star_001")
    worker = Unit(id="u_worker", type="worker", owner="alice", location_id="star_001")
    idx = select_build_option(
        "alice", "city", "star_001", m, [hub], [worker], overrides={},
    )
    assert idx == 1
    act = BuildBuildingAction(location_id="star_001", building_type="city")
    assert check_build_building("alice", act, m, [hub], [worker]) is None
