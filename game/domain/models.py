# domain/models.py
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


class LocationType(str, Enum):
    STAR = "star"
    ASTEROID_FIELD = "asteroid_field"
    CRYSTAL_FIELD = "crystal_field"


class BuildingType(str, Enum):
    EXTRACTOR = "extractor"
    CITY = "city"
    SHIPYARD = "shipyard"
    GATE = "gate"
    LOGISTICS_HUB = "logistics_hub"


class UnitType(str, Enum):
    SCOUT = "scout"


class ResourceType(str, Enum):
    METAL = "metal"
    CRYSTALS = "crystals"


@dataclass
class Player:
    login: str
    password_hash: str
    letter: str
    metal: int = 0
    crystals: int = 0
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
    type: LocationType
    x: float
    y: float
    owner: str | None = None


@dataclass
class Star(Location):
    type: Literal[LocationType.STAR] = field(
        init=False, default=LocationType.STAR
    )


@dataclass
class AsteroidField(Location):
    type: Literal[LocationType.ASTEROID_FIELD] = field(
        init=False, default=LocationType.ASTEROID_FIELD
    )


@dataclass
class CrystalField(Location):
    type: Literal[LocationType.CRYSTAL_FIELD] = field(
        init=False, default=LocationType.CRYSTAL_FIELD
    )


AnyLocation = Union[Star, AsteroidField, CrystalField]


@dataclass
class GameMap:
    width: float
    height: float
    locations: dict[str, AnyLocation] = field(default_factory=dict)
    reserve_locations: list[AnyLocation] = field(default_factory=list)


@dataclass
class Building:
    id: str
    type: BuildingType
    owner: str
    location_id: str


@dataclass
class Unit:
    id: str
    type: UnitType
    owner: str
    location_id: str
    # Маршрут долгосрочного перемещения: список id локаций (без текущей)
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


@dataclass
class BuildBuildingAction:
    kind: Literal["build_building"] = "build_building"
    location_id: str = ""
    building_type: BuildingType = BuildingType.EXTRACTOR


@dataclass
class ProduceUnitAction:
    kind: Literal["produce_unit"] = "produce_unit"
    location_id: str = ""
    unit_type: UnitType = UnitType.SCOUT


@dataclass
class MoveUnitAction:
    kind: Literal["move_unit"] = "move_unit"
    unit_id: str = ""
    target_location_id: str = ""


@dataclass
class CancelConstructionAction:
    kind: Literal["cancel_construction"] = "cancel_construction"
    construction_site_id: str = ""


@dataclass
class BattleAction:
    kind: Literal["battle"] = "battle"
    location_id: str = ""
    target_login: str | None = None


Action = Union[
    BuildBuildingAction,
    ProduceUnitAction,
    MoveUnitAction,
    CancelConstructionAction,
    BattleAction,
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
