# domain/logistics.py
from __future__ import annotations

import math

from domain.game_rules import GameRules
from domain.models import Building, BuildingType, GameMap


def distance(game_map: GameMap, a_id: str, b_id: str) -> float:
    a = game_map.locations[a_id]
    b = game_map.locations[b_id]
    return math.hypot(a.x - b.x, a.y - b.y)


def logistics_centers(buildings: list[Building]) -> list[tuple[str, str, str]]:
    """
    Центры логистики: (location_id, owner, kind) для города или хаба.
    """
    centers = []
    for b in buildings:
        if b.type in (BuildingType.CITY, BuildingType.LOGISTICS_HUB):
            centers.append((b.location_id, b.owner, b.type.value))
    return centers


def has_gate_at(owner: str, location_id: str, buildings: list[Building]) -> bool:
    return any(
        b.owner == owner
        and b.location_id == location_id
        and b.type is BuildingType.GATE
        for b in buildings
    )


def centers_connected(
    game_map: GameMap,
    loc_a: str,
    loc_b: str,
) -> bool:
    """Две логистические точки связаны, если их окружности пересекаются (dist <= 2R)."""
    return distance(game_map, loc_a, loc_b) <= 2 * GameRules.LOGISTICS_RADIUS


def connected_components(
    owner: str,
    game_map: GameMap,
    buildings: list[Building],
) -> list[list[str]]:
    """
    Компоненты связности логистических центров игрока по правилу пересечения окружностей.
    Возвращает список списков location_id.
    """
    own = [loc_id for loc_id, own, _ in logistics_centers(buildings) if own == owner]
    seen: set[str] = set()
    comps: list[list[str]] = []
    for start in own:
        if start in seen:
            continue
        stack = [start]
        seen.add(start)
        comp: list[str] = []
        while stack:
            cur = stack.pop()
            comp.append(cur)
            for other in own:
                if other in seen:
                    continue
                if centers_connected(game_map, cur, other):
                    seen.add(other)
                    stack.append(other)
        comps.append(comp)
    return comps


def location_in_logistics_zone(
    owner: str,
    location_id: str,
    game_map: GameMap,
    buildings: list[Building],
) -> tuple[bool, bool]:
    """
    Возвращает (in_zone, connected_to_gate).
    in_zone — локация в радиусе R какого-либо своего центра.
    connected_to_gate — этот центр принадлежит компоненте, где есть врата
    (или цепочка компонент, соединённая с вратами через пересечение окружностей).
    """
    radius = GameRules.LOGISTICS_RADIUS
    centers = [
        (loc_id, kind)
        for loc_id, own, kind in logistics_centers(buildings)
        if own == owner
    ]
    if not centers:
        return False, False

    gate_locs = {
        loc_id for loc_id, _ in centers if has_gate_at(owner, loc_id, buildings)
    }

    # компоненты связности
    comps = connected_components(owner, game_map, buildings)
    # какие компоненты содержат врата
    comp_connected = []
    for comp in comps:
        comp_connected.append(any(loc in gate_locs for loc in comp))

    in_zone = False
    connected_to_gate = False
    for comp, comp_has_gate in zip(comps, comp_connected):
        for center_id in comp:
            if distance(game_map, location_id, center_id) <= radius:
                in_zone = True
                if comp_has_gate:
                    connected_to_gate = True
                    break
        if connected_to_gate:
            break
    return in_zone, connected_to_gate