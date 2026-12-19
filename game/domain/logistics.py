from __future__ import annotations

import math

from domain import stats as _stats
from domain.models import Building, GameMap, Unit
from domain.tags import TAG_GATE, TAG_LOGISTICS_CENTER, has_tag


def distance(game_map: GameMap, a_id: str, b_id: str) -> float:
    a = game_map.locations[a_id]
    b = game_map.locations[b_id]
    return math.hypot(a.x - b.x, a.y - b.y)


def logistics_centers(
    buildings: list[Building],
    units: list[Unit] | None = None,
    overrides: dict | None = None,
) -> list[tuple[str, str, str]]:
    centers = []
    for b in buildings:
        st = _stats.resolve_building_stats(
            b.type, login=b.owner, object_id=b.id, overrides=overrides
        )
        if has_tag(st, TAG_LOGISTICS_CENTER):
            centers.append((b.location_id, b.owner, b.type))
    for u in units or []:
        st = _stats.resolve_unit_stats(
            u.type, login=u.owner, object_id=u.id, overrides=overrides
        )
        if has_tag(st, TAG_LOGISTICS_CENTER):
            centers.append((u.location_id, u.owner, u.type))
    return centers
def has_gate_at(
    owner: str,
    location_id: str,
    buildings: list[Building],
    units: list[Unit] | None = None,
    overrides: dict | None = None,
) -> bool:
    for b in buildings:
        if b.owner != owner or b.location_id != location_id:
            continue
        st = _stats.resolve_building_stats(
            b.type, login=b.owner, object_id=b.id, overrides=overrides
        )
        if has_tag(st, TAG_GATE):
            return True
    for u in units or []:
        if u.owner != owner or u.location_id != location_id:
            continue
        st = _stats.resolve_unit_stats(
            u.type, login=u.owner, object_id=u.id, overrides=overrides
        )
        if has_tag(st, TAG_GATE):
            return True
    return False
def centers_connected(
    game_map: GameMap,
    loc_a: str,
    loc_b: str,
    overrides: dict | None = None,
) -> bool:
    radius = _stats.logistics_radius()
    return distance(game_map, loc_a, loc_b) <= 2 * radius


def connected_components(
    owner: str,
    game_map: GameMap,
    buildings: list[Building],
    units: list[Unit] | None = None,
    overrides: dict | None = None,
) -> list[list[str]]:
    own = [
        loc_id
        for loc_id, own, _ in logistics_centers(buildings, units, overrides)
        if own == owner
    ]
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
                if centers_connected(game_map, cur, other, overrides):
                    seen.add(other)
                    stack.append(other)
        comps.append(comp)
    return comps


def location_in_logistics_zone(
    owner: str,
    location_id: str,
    game_map: GameMap,
    buildings: list[Building],
    units: list[Unit] | None = None,
    overrides: dict | None = None,
) -> tuple[bool, bool]:
    radius = _stats.logistics_radius()
    centers = [
        (loc_id, kind)
        for loc_id, own, kind in logistics_centers(buildings, units, overrides)
        if own == owner
    ]
    if not centers:
        return False, False

    gate_locs = {
        loc_id
        for loc_id, _ in centers
        if has_gate_at(owner, loc_id, buildings, units, overrides)
    }
    comps = connected_components(owner, game_map, buildings, units, overrides)
    comp_connected = [any(loc in gate_locs for loc in comp) for comp in comps]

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
