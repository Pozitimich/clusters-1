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


def build_neighbor_graph(game_map: GameMap) -> dict[str, list[str]]:
    """
    Граф соседства локаций: две локации — соседи, если расстояние между
    ними <= SCOUT_RANGE. Строится один раз за O(N^2).
    """
    locs = list(game_map.locations.values())
    r = GameRules.SCOUT_RANGE
    graph: dict[str, list[str]] = {loc.id: [] for loc in locs}
    for i, a in enumerate(locs):
        for b in locs[i + 1:]:
            if math.hypot(a.x - b.x, a.y - b.y) <= r:
                graph[a.id].append(b.id)
                graph[b.id].append(a.id)
    return graph


def _build_route(
    source_id: str,
    target_id: str,
    game_map: GameMap,
    neighbor_graph: dict[str, list[str]] | None = None,
) -> list[str]:
    """
    Кратчайший по числу шагов маршрут от source_id до target_id по графу
    соседства (BFS). Возвращает список id локаций (без source, включая target).
    Пустой список, если цель недостижима.
    """
    if source_id == target_id:
        return []
    if neighbor_graph is None:
        neighbor_graph = build_neighbor_graph(game_map)
    if target_id not in game_map.locations:
        return []

    from collections import deque

    prev: dict[str, str | None] = {source_id: None}
    queue: deque[str] = deque([source_id])
    while queue:
        cur = queue.popleft()
        for nxt in neighbor_graph.get(cur, []):
            if nxt in prev:
                continue
            prev[nxt] = cur
            if nxt == target_id:
                # восстановить путь
                route: list[str] = []
                node: str | None = target_id
                while node is not None and node != source_id:
                    route.append(node)
                    node = prev[node]
                route.reverse()
                return route
            queue.append(nxt)
    return []


def build_reachable_from(
    source_id: str,
    neighbor_graph: dict[str, list[str]],
) -> set[str]:
    """Множество локаций, достижимых из source_id за любое число шагов."""
    from collections import deque

    seen = {source_id}
    queue: deque[str] = deque([source_id])
    while queue:
        cur = queue.popleft()
        for nxt in neighbor_graph.get(cur, []):
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return seen


def check_move_unit(
    login,
    action,
    game_map,
    units,
    drafts_with_moves,
    neighbor_graph=None,
):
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
    route = _build_route(source.id, target.id, game_map, neighbor_graph)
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
