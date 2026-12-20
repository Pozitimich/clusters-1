from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING, Literal, Union

if TYPE_CHECKING:
    from domain.game_rules import SessionConfig


class SessionStatus(str, Enum):
    CREATED = "created"
    REGISTRATION = "registration"
    ACTIVE = "active"
    FINISHED = "finished"
    ARCHIVED = "archived"


@dataclass
class Player:
    login: str
    password_hash: str
    letter: str
    resources: dict[str, int] = field(default_factory=dict)
    eliminated: bool = False
    pending_spawn: bool = False


@dataclass
class Session:
    id: str
    status: SessionStatus
    turn: int
    config: "SessionConfig"
    players: dict[str, Player] = field(default_factory=dict)
    used_letters: list[str] = field(default_factory=list)
    registration_open: bool = True


@dataclass
class Location:
    id: str
    type: str
    x: float
    y: float
    owner: str | None = None


@dataclass
class GameMap:
    width: float
    height: float
    locations: dict[str, Location] = field(default_factory=dict)
    reserve_locations: list[Location] = field(default_factory=list)
    version: int = 1


@dataclass
class Building:
    id: str
    type: str
    owner: str
    location_id: str


@dataclass
class Unit:
    id: str
    type: str
    owner: str
    location_id: str
    route: list[str] = field(default_factory=list)


@dataclass
class ConstructionSite:
    id: str
    owner: str
    target_kind: Literal["building", "unit"]
    type_name: str
    location_id: str
    turns_left: int
    started_turn: int
    replace_types: list[str] = field(default_factory=list)
    min_builder_level: int = 0


@dataclass
class BuildBuildingAction:
    kind: Literal["build_building"] = "build_building"
    location_id: str = ""
    building_type: str = ""
    option_index: int | None = None


@dataclass
class ProduceUnitAction:
    kind: Literal["produce_unit"] = "produce_unit"
    location_id: str = ""
    unit_type: str = ""


@dataclass
class MoveUnitAction:
    kind: Literal["move_unit"] = "move_unit"
    unit_id: str = ""
    target_location_id: str = ""
    route: list[str] = field(default_factory=list)


@dataclass
class CancelConstructionAction:
    kind: Literal["cancel_construction"] = "cancel_construction"
    construction_site_id: str = ""


@dataclass
class BattleAction:
    kind: Literal["battle"] = "battle"
    location_id: str = ""
    target_login: str | None = None


@dataclass
class DemolishAction:
    kind: Literal["demolish"] = "demolish"
    target_kind: str = ""
    target_id: str = ""


Action = Union[
    BuildBuildingAction,
    ProduceUnitAction,
    MoveUnitAction,
    CancelConstructionAction,
    BattleAction,
    DemolishAction,
]


@dataclass
class OrderDraft:
    player_login: str
    turn: int
    actions: list[Action] = field(default_factory=list)
    saved_at: str | None = None


@dataclass
class TurnSnapshot:
    turn: int
    state: dict


@dataclass
class MoveRecord:
    unit_id: str
    owner: str
    from_location_id: str
    to_location_id: str
    route: list[str] = field(default_factory=list)
    from_index: int = -1
    to_index: int = -1


@dataclass
class GameLogEntry:
    turn: int
    level: Literal["info", "warning", "error"]
    player_login: str | None
    message: str
    action: dict | None = None


@dataclass
class ScoreReport:
    turn: int
    players: dict[str, int] = field(default_factory=dict)
    details: dict[str, dict] = field(default_factory=dict)
