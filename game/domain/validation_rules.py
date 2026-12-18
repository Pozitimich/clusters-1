# domain/validation_rules.py
from __future__ import annotations

import math
from dataclasses import dataclass

from domain.game_rules import GameRules
from domain.models import (
    Action,
    BattleAction,
    BuildBuildingAction,
    Building,
    BuildingType,
    CancelConstructionAction,
    ConstructionSite,
    GameMap,
    LocationType,
    MoveUnitAction,
    ProduceUnitAction,
    Unit,
)


@dataclass
class ActionValidation:
    index: int
    available: bool
    reason: str | None = None


def _has_foreign_building(login, location_id, buildings):
    return any(
        b.location_id == location_id and b.owner != login for b in buildings
    )


def _has_own_building_of_type(login, location_id, building_type, buildings):
    return any(
        b.owner == login
        and b.location_id == location_id
        and b.type is building_type
        for b in buildings
    )


def _has_own_shipyard(login, location_id, buildings):
    return _has_own_building_of_type(
        login, location_id, BuildingType.SHIPYARD, buildings
    )


def _has_own_city(login, location_id, buildings):
    return _has_own_building_of_type(
        login, location_id, BuildingType.CITY, buildings
    )


def side_power(login, location_id, buildings, units):
    own = 0
    enemy = 0
    for u in units:
        if u.location_id != location_id:
            continue
        p = GameRules.UNIT_POWER.get(u.type.value, 0)
        if u.owner == login:
            own += p
        else:
            enemy += p
    for b in buildings:
        if b.location_id != location_id:
            continue
        p = GameRules.BUILDING_POWER.get(b.type.value, 0)
        if b.owner == login:
            own += p
        else:
            enemy += p
    return own, enemy


def power_against(login, target_login, location_id, buildings, units):
    own = 0
    enemy = 0
    for u in units:
        if u.location_id != location_id:
            continue
        p = GameRules.UNIT_POWER.get(u.type.value, 0)
        if u.owner == login:
            own += p
        elif target_login is not None and u.owner == target_login:
            enemy += p
    for b in buildings:
        if b.location_id != location_id:
            continue
        p = GameRules.BUILDING_POWER.get(b.type.value, 0)
        if b.owner == login:
            own += p
        elif target_login is None and b.owner is None:
            enemy += p
        elif b.owner == target_login:
            enemy += p
    return own, enemy


def owners_on_location(location_id, buildings, units):
    owners = set()
    for u in units:
        if u.location_id == location_id and u.owner is not None:
            owners.add(u.owner)
    for b in buildings:
        if b.location_id == location_id and b.owner is not None:
            owners.add(b.owner)
    return sorted(owners)


def _has_own_object(login, location_id, buildings, units):
    return any(
        u.location_id == location_id and u.owner == login for u in units
    ) or any(
        b.location_id == location_id and b.owner == login for b in buildings
    )


def check_build_building(login, action, game_map, buildings, units):
    loc = game_map.locations.get(action.location_id)
    if loc is None:
        return "location does not exist"

    bname = action.building_type.value
    allowed = GameRules.BUILDABLE_BUILDINGS.get(loc.type.value, set())
    if bname not in allowed:
        return f"building {bname} not allowed on {loc.type.value}"

    if _has_own_building_of_type(
        login, action.location_id, action.building_type, buildings
    ):
        return "building of this type already exists at this location"

    if _has_foreign_building(login, action.location_id, buildings):
        return "foreign buildings present at this location"

    if not _has_own_object(login, action.location_id, buildings, units):
        return "no own object at this location"

    if loc.type is LocationType.STAR:
        if action.building_type is BuildingType.SHIPYARD:
            if not _has_own_city(login, action.location_id, buildings):
                return "city must be built before shipyard"
        if action.building_type is BuildingType.GATE:
            if not _has_own_city(login, action.location_id, buildings):
                return "gate requires city"

    if action.building_type is BuildingType.LOGISTICS_HUB:
        if _has_own_city(login, action.location_id, buildings):
            return "logistics hub not allowed in a location with city"

    own_power, enemy_power = side_power(
        login, action.location_id, buildings, units
    )
    if own_power < enemy_power:
        return "own power is less than enemy power"

    return None


def check_produce_unit(login, action, game_map, buildings, construction_sites):
    loc = game_map.locations.get(action.location_id)
    if loc is None:
        return "location does not exist"
    if not _has_own_shipyard(login, action.location_id, buildings):
        return "no own shipyard at this location"
    busy = any(
        cs.owner == login
        and cs.location_id == action.location_id
        and cs.target_kind == "unit"
        for cs in construction_sites
    )
    if busy:
        return "shipyard is busy with unit production"
    return None


def _build_route(source_id, target_id, game_map):
    route = []
    current = source_id
    target = game_map.locations[target_id]
    guard = 0
    while current != target_id and guard < 200:
        guard += 1
        cur = game_map.locations[current]
        candidates = [
            loc for loc in game_map.locations.values()
            if loc.id != current
            and math.hypot(loc.x - cur.x, loc.y - cur.y) <= GameRules.SCOUT_RANGE
        ]
        if not candidates:
            return []
        nxt = min(
            candidates,
            key=lambda l: math.hypot(l.x - target.x, l.y - target.y),
        )
        route.append(nxt.id)
        current = nxt.id
    return route if route and route[-1] == target_id else []


def check_move_unit(login, action, game_map, units, drafts_with_moves):
    unit = next((u for u in units if u.id == action.unit_id), None)
    if unit is None:
        return "unit does not exist"
    if unit.owner != login:
        return "unit does not belong to player"
    if unit.id in drafts_with_moves:
        return "unit already has a move order in this draft"
    target = game_map.locations.get(action.target_location_id)
    if target is None:
        return "target location does not exist"
    source = game_map.locations.get(unit.location_id)
    if source is None:
        return "unit source location does not exist"
    if source.id == target.id:
        return "unit is already at this location"
    dist = math.hypot(source.x - target.x, source.y - target.y)
    if dist <= GameRules.SCOUT_RANGE:
        return None
    route = _build_route(source.id, target.id, game_map)
    if not route:
        return "target is unreachable"
    return None


def check_cancel_construction(login, action, construction_sites, current_turn):
    site = next(
        (cs for cs in construction_sites if cs.id == action.construction_site_id),
        None,
    )
    if site is None:
        return "construction site does not exist"
    if site.owner != login:
        return "construction site does not belong to player"
    if site.started_turn != current_turn:
        return "can only cancel construction started this turn"
    return None


def check_battle(login, action, game_map, buildings, units):
    loc = game_map.locations.get(action.location_id)
    if loc is None:
        return "location does not exist"
    own_units = [
        u for u in units
        if u.location_id == action.location_id and u.owner == login
    ]
    if not own_units:
        return "no own units at this location"
    owners = owners_on_location(action.location_id, buildings, units)
    enemies = [o for o in owners if o != login]
    neutral_buildings = [
        b for b in buildings
        if b.location_id == action.location_id and b.owner is None
    ]
    if not enemies and not neutral_buildings:
        return "no enemy objects at this location"
    if action.target_login is not None:
        if action.target_login == login:
            return "cannot fight yourself"
        if action.target_login not in enemies:
            return "target player has no objects at this location"
        target = action.target_login
        own_power, enemy_power = power_against(
            login, target, action.location_id, buildings, units
        )
        if own_power < enemy_power:
            return "own power is less than enemy power"
        if own_power == enemy_power:
            target_units = [
                u for u in units
                if u.location_id == action.location_id and u.owner == target
            ]
            if not target_units:
                return "tie without enemy units: battle not allowed"
        return None
    if len(enemies) == 1:
        return None
    if len(enemies) > 1:
        return "multiple enemies: choose target_login"
    if neutral_buildings:
        own_power, enemy_power = power_against(
            login, None, action.location_id, buildings, units
        )
        if own_power < enemy_power:
            return "own power is less than enemy power"
        return None
    return "no enemy objects at this location"
