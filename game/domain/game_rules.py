# domain/game_rules.py
from dataclasses import dataclass
from typing import ClassVar


class GameRules:
    START_METAL: ClassVar[int] = 10
    START_CRYSTALS: ClassVar[int] = 3

    START_LOADOUT: ClassVar[dict] = {
        "metal": START_METAL,
        "crystals": START_CRYSTALS,
        "buildings": {"city": 1, "shipyard": 1, "gate": 1},
        "units": {"scout": 1},
    }

    COST_METAL: ClassVar[dict] = {
        "extractor": 4,
        "city": 15,
        "shipyard": 5,
        "gate": 0,
        "logistics_hub": 3,
        "scout": 2,
    }
    COST_CRYSTALS: ClassVar[dict] = {
        "extractor": 0,
        "city": 5,
        "shipyard": 1,
        "gate": 5,
        "logistics_hub": 0,
        "scout": 1,
    }

    BUILD_TURNS: ClassVar[dict] = {
        "extractor": 1,
        "city": 2,
        "shipyard": 2,
        "gate": 1,
        "logistics_hub": 1,
        "scout": 2,
    }

    SCOUT_RANGE: ClassVar[float] = 3.0
    SESSION_TURNS: ClassVar[int] = 10

    EXTRACTOR_INCOME: ClassVar[dict] = {
        "asteroid_field": {"metal": 2},
        "crystal_field": {"crystals": 2},
    }

    CITY_INCOME: ClassVar[dict] = {"metal": 1}

    BUILDABLE_BUILDINGS: ClassVar[dict] = {
        "star": {"city", "shipyard", "gate", "logistics_hub"},
        "asteroid_field": {"extractor", "logistics_hub"},
        "crystal_field": {"extractor", "logistics_hub"},
    }

    TURN_PHASES: ClassVar[tuple] = (
        "income",
        "construction",
        "unit_production",
        "movement",
        "battle",
        "cleanup",
    )

    PLAYER_LETTERS: ClassVar[str] = (
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        "abcdefghijklmnopqrstuvwxyz"
    )

    PLAYER_COLORS: ClassVar[list[str]] = [
        "#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4",
        "#46f0f0", "#f032e6", "#bcf60c", "#fabebe", "#008080",
        "#e6beff", "#9a6324", "#fffac8", "#800000", "#aaffc3",
        "#808000", "#ffd8b1", "#000075", "#808080", "#000000",
    ]

    SCORE_WEIGHTS: ClassVar[dict] = {
        "city": 20,
        "shipyard": 10,
        "extractor": 6,
        "gate": 8,
        "logistics_hub": 4,
        "scout": 16,
        "metal": 1,
        "crystals": 2,
    }

    UNIT_POWER: ClassVar[dict] = {"scout": 2}
    BUILDING_POWER: ClassVar[dict] = {
        "extractor": 1,
        "city": 3,
        "shipyard": 2,
        "gate": 1,
        "logistics_hub": 1,
    }

    LOGISTICS_RADIUS: ClassVar[float] = 4.0
    LOGISTICS_CONNECT_RADIUS: ClassVar[float] = 2 * LOGISTICS_RADIUS


@dataclass
class SessionConfig:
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


def player_color_for_letter(letter: str) -> str:
    idx = GameRules.PLAYER_LETTERS.find(letter)
    if idx < 0:
        return "#808080"
    return GameRules.PLAYER_COLORS[idx % len(GameRules.PLAYER_COLORS)]
