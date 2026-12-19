from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar


class GameRules:
    """
    Движковые константы, не относящиеся к конкретным сущностям.
    Характеристики зданий/юнитов/локаций/ресурсов — в defaults.json.
    """

    SESSION_TURNS: ClassVar[int] = 10
    TURN_PHASES: ClassVar[tuple] = (
        "income", "construction", "unit_production", "movement", "battle", "cleanup",
    )
    PLAYER_LETTERS: ClassVar[str] = (
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    )
    PLAYER_COLORS: ClassVar[list[str]] = [
        "#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4",
        "#46f0f0", "#f032e6", "#bcf60c", "#fabebe", "#008080",
        "#e6beff", "#9a6324", "#fffac8", "#800000", "#aaffc3",
        "#808000", "#ffd8b1", "#000075", "#808080", "#000000",
    ]


@dataclass
class SessionConfig:
    session_id: str
    map_width: float
    map_height: float
    target_location_count: int
    location_ratios: dict[str, float]
    min_distance: float
    seed: int | None = None
    session_turns: int | None = None
    spawn_mode: str = "free"


def player_color_for_letter(letter: str) -> str:
    idx = GameRules.PLAYER_LETTERS.find(letter)
    if idx < 0:
        return "#808080"
    return GameRules.PLAYER_COLORS[idx % len(GameRules.PLAYER_COLORS)]
