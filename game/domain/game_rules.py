# domain/game_rules.py
from dataclasses import dataclass
from typing import ClassVar


class GameRules:
    START_METAL: ClassVar[int] = 10
    START_CRYSTALS: ClassVar[int] = 3

    START_LOADOUT: ClassVar[dict] = {
        "metal": START_METAL,
        "crystals": START_CRYSTALS,
        "buildings": {"shipyard": 1},
        "units": {"scout": 1},
    }

    COST_METAL: ClassVar[dict] = {
        "extractor": 4,
        "shipyard": 10,
        "scout": 2,
    }
    COST_CRYSTALS: ClassVar[dict] = {
        "extractor": 0,
        "shipyard": 5,
        "scout": 1,
    }

    BUILD_TURNS: ClassVar[dict] = {
        "extractor": 1,
        "shipyard": 3,
        "scout": 2,
    }

    SCOUT_RANGE: ClassVar[float] = 3.0
    SESSION_TURNS: ClassVar[int] = 10

    EXTRACTOR_INCOME: ClassVar[dict] = {
        "asteroid_field": {"metal": 2},
        "crystal_field": {"crystals": 2},
    }

    SHIPYARD_INCOME: ClassVar[dict] = {
        "metal": 1
    }

    BUILDABLE_BUILDINGS: ClassVar[dict] = {
        "star": {"shipyard"},
        "asteroid_field": {"extractor"},
        "crystal_field": {"extractor"},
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
        "shipyard": 20,
        "extractor": 6,
        "scout": 16,
        "metal": 1,
        "crystals": 2,
    }

    # Боевая сила
    UNIT_POWER: ClassVar[dict] = {
        "scout": 2,
    }
    BUILDING_POWER: ClassVar[dict] = {
        "extractor": 1,
        "shipyard": 3,
    }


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
    spawn_mode: str = "free"   # "free" | "reserve"


def player_color_for_letter(letter: str) -> str:
    idx = GameRules.PLAYER_LETTERS.find(letter)
    if idx < 0:
        return "#808080"
    return GameRules.PLAYER_COLORS[idx % len(GameRules.PLAYER_COLORS)]
