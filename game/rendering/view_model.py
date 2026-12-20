from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ResourceProjectionView:
    current: int
    income: int
    spent: int
    expected: int


@dataclass
class PlayerView:
    login: str
    letter: str
    color: str
    resources: dict[str, ResourceProjectionView] = field(default_factory=dict)


@dataclass
class BuildingView:
    id: str
    type: str
    owner_letter: str
    owner_color: str
    is_mine: bool
    owner_login: str = ""


@dataclass
class UnitView:
    id: str
    type: str
    owner_letter: str
    owner_color: str
    is_mine: bool
    owner_login: str = ""
    route: list[str] = field(default_factory=list)


@dataclass
class ConstructionSiteView:
    id: str
    target_kind: str
    type_name: str
    owner_letter: str
    owner_color: str
    is_mine: bool
    turns_left: int
    cancellable: bool


@dataclass
class LocationView:
    id: str
    type: str
    x: float
    y: float
    owner_letter: str | None
    owner_color: str | None
    gate_color: str | None = None
    buildings: list[BuildingView] = field(default_factory=list)
    units: list[UnitView] = field(default_factory=list)
    construction_sites: list[ConstructionSiteView] = field(default_factory=list)
    logistics_connected: bool = False
    logistics_in_zone: bool = False


@dataclass
class ActionDescriptorView:
    kind: str
    location_id: str
    type_name: str
    label: str


@dataclass
class MoveView:
    unit_id: str
    owner_letter: str
    owner_color: str
    from_location_id: str
    to_location_id: str
    is_mine: bool
    route: list[str] = field(default_factory=list)
    from_index: int = -1
    to_index: int = -1


@dataclass
class DraftActionView:
    kind: str
    location_id: str | None = None
    type_name: str | None = None
    unit_id: str | None = None
    target_location_id: str | None = None
    construction_site_id: str | None = None
    target_login: str | None = None
    target_kind: str | None = None
    target_id: str | None = None
    option_index: int | None = None


@dataclass
class RulesView:
    locations: dict[str, dict]
    resources: dict[str, dict]
    buildings: dict[str, dict]
    units: dict[str, dict]
    player_colors: list
    player_letters: str
    logistics_radius: float
    logistics_connect_radius: float = 0.0
    tag_groups: dict[str, list[str]] = field(default_factory=dict)


@dataclass
class GameViewModel:
    session_id: str
    turn: int
    status: str
    registration_open: bool
    player: PlayerView
    locations: list[LocationView]
    available_actions: list[ActionDescriptorView]
    draft: list[DraftActionView]
    map_width: float
    map_height: float
    rules: RulesView
    map_version: int = 1
    moves: list[MoveView] = field(default_factory=list)
    viewing_turn: int | None = None
    is_history: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "turn": self.turn,
            "status": self.status,
            "registration_open": self.registration_open,
            "player": {
                "login": self.player.login,
                "letter": self.player.letter,
                "color": self.player.color,
                "resources": {
                    name: rv.__dict__ for name, rv in self.player.resources.items()
                },
            },
            "locations": [
                {
                    "id": loc.id,
                    "type": loc.type,
                    "x": loc.x,
                    "y": loc.y,
                    "owner_letter": loc.owner_letter,
                    "owner_color": loc.owner_color,
                    "buildings": [b.__dict__ for b in loc.buildings],
                    "units": [u.__dict__ for u in loc.units],
                    "construction_sites": [c.__dict__ for c in loc.construction_sites],
                    "logistics_connected": loc.logistics_connected,
                    "logistics_in_zone": loc.logistics_in_zone,
                }
                for loc in self.locations
            ],
            "available_actions": [a.__dict__ for a in self.available_actions],
            "draft": [d.__dict__ for d in self.draft],
            "map_width": self.map_width,
            "map_height": self.map_height,
            "map_version": self.map_version,
            "moves": [m.__dict__ for m in self.moves],
            "viewing_turn": self.viewing_turn,
            "is_history": self.is_history,
            "rules": {
                "locations": self.rules.locations,
                "resources": self.rules.resources,
                "buildings": self.rules.buildings,
                "units": self.rules.units,
                "player_colors": self.rules.player_colors,
                "player_letters": self.rules.player_letters,
                "logistics_radius": self.rules.logistics_radius,
                "logistics_connect_radius": self.rules.logistics_connect_radius,
                "tag_groups": self.rules.tag_groups,
            },
        }
