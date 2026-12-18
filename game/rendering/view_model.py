# rendering/view_model.py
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
    metal: ResourceProjectionView
    crystals: ResourceProjectionView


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
    buildings: list[BuildingView] = field(default_factory=list)
    units: list[UnitView] = field(default_factory=list)
    construction_sites: list[ConstructionSiteView] = field(default_factory=list)
    logistics_connected: bool = False


@dataclass
class ActionDescriptorView:
    kind: str
    location_id: str
    type_name: str
    label: str


@dataclass
class DraftActionView:
    kind: str
    location_id: str | None = None
    type_name: str | None = None
    unit_id: str | None = None
    target_location_id: str | None = None
    construction_site_id: str | None = None
    target_login: str | None = None


@dataclass
class RulesView:
    cost_metal: dict
    cost_crystals: dict
    build_turns: dict
    scout_range: float
    buildable_buildings: dict
    extractor_income: dict
    player_colors: list
    player_letters: str
    unit_power: dict
    building_power: dict
    logistics_radius: float
    city_income: dict
    logistics_connect_radius: float = 0.0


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
                "metal": self.player.metal.__dict__,
                "crystals": self.player.crystals.__dict__,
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
                }
                for loc in self.locations
            ],
            "available_actions": [a.__dict__ for a in self.available_actions],
            "draft": [d.__dict__ for d in self.draft],
            "map_width": self.map_width,
            "map_height": self.map_height,
            "rules": {
                "cost_metal": self.rules.cost_metal,
                "cost_crystals": self.rules.cost_crystals,
                "build_turns": self.rules.build_turns,
                "scout_range": self.rules.scout_range,
                "buildable_buildings": self.rules.buildable_buildings,
                "extractor_income": self.rules.extractor_income,
                "player_colors": self.rules.player_colors,
                "player_letters": self.rules.player_letters,
                "unit_power": self.rules.unit_power,
                "building_power": self.rules.building_power,
                "logistics_radius": self.rules.logistics_radius,
                "logistics_connect_radius": self.rules.logistics_connect_radius,
                "city_income": self.rules.city_income,
            },
        }
