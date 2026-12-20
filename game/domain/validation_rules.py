from __future__ import annotations

import math
from dataclasses import dataclass

from domain import stats as _stats
from domain.models import (
    Action,
    BattleAction,
    BuildBuildingAction,
    Building,
    CancelConstructionAction,
    ConstructionSite,
    GameMap,
    MoveUnitAction,
    ProduceUnitAction,
    Unit,
)
from domain.tags import (
    TAG_CAN_FIGHT,
    TAG_CAN_PRODUCE,
    TAG_MOVABLE,
    expand_names,
    has_tag,
)

LOGISTICS_ZONE_REQUIREMENT = "logistics_zone"


@dataclass
class ActionValidation:
    index: int
    available: bool
    reason: str | None = None


def _own_buildings_at(login, location_id, buildings):
    return [
        b for b in buildings
        if b.location_id == location_id and b.owner == login
    ]


def _has_foreign_building(login, location_id, buildings):
    return any(
        b.location_id == location_id and b.owner != login for b in buildings
    )


def _has_own_building_of_type(login, location_id, building_type, buildings):
    return any(
        b.owner == login
        and b.location_id == location_id
        and b.type == building_type
        for b in buildings
    )


def _has_own_type(login, location_id, type_name, buildings, units, overrides):
    for b in buildings:
        if b.owner == login and b.location_id == location_id and b.type == type_name:
            return True
    for u in units:
        if u.owner == login and u.location_id == location_id and u.type == type_name:
            return True
    return False
def _has_own_shipyard(login, location_id, buildings, overrides):
    return any(
        b.owner == login
        and b.location_id == location_id
        and has_tag(_stats.resolve_building_stats(b.type, login=b.owner, object_id=b.id, overrides=overrides), TAG_CAN_PRODUCE)
        for b in buildings
    )
def side_power(login, location_id, buildings, units, overrides=None):
    own = 0
    enemy = 0
    for u in units:
        if u.location_id != location_id:
            continue
        st = _stats.resolve_unit_stats(u.type, login=u.owner, object_id=u.id, overrides=overrides)
        p = st.get("power", 0)
        if u.owner == login:
            own += p
        else:
            enemy += p
    for b in buildings:
        if b.location_id != location_id:
            continue
        st = _stats.resolve_building_stats(b.type, login=b.owner, object_id=b.id, overrides=overrides)
        p = st.get("power", 0)
        if b.owner == login:
            own += p
        else:
            enemy += p
    return own, enemy
def power_against(login, target_login, location_id, buildings, units, overrides=None):
    own = 0
    enemy = 0
    for u in units:
        if u.location_id != location_id:
            continue
        st = _stats.resolve_unit_stats(u.type, login=u.owner, object_id=u.id, overrides=overrides)
        p = st.get("power", 0)
        if u.owner == login:
            own += p
        elif target_login is not None and u.owner == target_login:
            enemy += p
    for b in buildings:
        if b.location_id != location_id:
            continue
        st = _stats.resolve_building_stats(b.type, login=b.owner, object_id=b.id, overrides=overrides)
        p = st.get("power", 0)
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


def check_build_building(login, action, game_map, buildings, units, overrides=None, construction_sites=None):
    loc = game_map.locations.get(action.location_id)
    if loc is None:
        return "location does not exist"

    bname = action.building_type
    if _has_own_building_of_type(
        login, action.location_id, action.building_type, buildings
    ):
        return "building of this type already exists at this location"

    if construction_sites:
        for cs in construction_sites:
            if (
                cs.owner == login
                and cs.location_id == action.location_id
                and cs.target_kind == "building"
                and cs.type_name == action.building_type
            ):
                return "building of this type is already under construction"

    if _has_foreign_building(login, action.location_id, buildings):
        return "foreign buildings present at this location"

    idx = select_build_option(
        login, bname, action.location_id, game_map, buildings, units,
        overrides, construction_sites, option_index=action.option_index,
    )
    if idx is None:
        return "no valid build option"

    own_power, enemy_power = side_power(
        login, action.location_id, buildings, units, overrides
    )
    if own_power < enemy_power:
        return "own power is less than enemy power"

    return None
def check_produce_unit(login, action, game_map, buildings, construction_sites, overrides=None):
    loc = game_map.locations.get(action.location_id)
    if loc is None:
        return "location does not exist"
    if not _has_own_shipyard(login, action.location_id, buildings, overrides):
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
def build_neighbor_graph(game_map: GameMap, range_override: float | None = None) -> dict[str, list[str]]:
    locs = list(game_map.locations.values())
    if range_override is not None:
        r = range_override
    else:
        r = _stats.unit_stats("scout").get("range", 0)
    graph: dict[str, list[str]] = {loc.id: [] for loc in locs}
    for i, a in enumerate(locs):
        for b in locs[i + 1:]:
            if math.hypot(a.x - b.x, a.y - b.y) <= r:
                graph[a.id].append(b.id)
                graph[b.id].append(a.id)
    return graph
def build_reachable_from(
    source_id: str,
    neighbor_graph: dict[str, list[str]],
) -> set[str]:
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


def _build_route(
    source_id: str,
    target_id: str,
    game_map: GameMap,
    neighbor_graph: dict[str, list[str]] | None = None,
    range_override: float | None = None,
) -> list[str]:
    if source_id == target_id:
        return []
    if neighbor_graph is None:
        neighbor_graph = build_neighbor_graph(game_map, range_override)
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
                route: list[str] = []
                node: str | None = target_id
                while node is not None and node != source_id:
                    route.append(node)
                    node = prev[node]
                route.reverse()
                return route
            queue.append(nxt)
    return []


def check_move_unit(
    login,
    action,
    game_map,
    units,
    drafts_with_moves,
    neighbor_graph=None,
    overrides=None,
):
    unit = next((u for u in units if u.id == action.unit_id), None)
    if unit is None:
        return "unit does not exist"
    if unit.owner != login:
        return "unit does not belong to player"
    st = _stats.resolve_unit_stats(unit.type, login=unit.owner, object_id=unit.id, overrides=overrides)
    if not has_tag(st, TAG_MOVABLE):
        return "unit is not movable"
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
    unit_range = st.get("range", 0)
    dist = math.hypot(source.x - target.x, source.y - target.y)
    if dist <= unit_range:
        return None
    route = list(getattr(action, "route", []) or [])
    if not route:
        return "route required for long move"
    return _route_is_valid(unit, source, target, route, unit_range, game_map)
def check_cancel_construction(login, action, construction_sites, current_turn):
    site = next(
        (cs for cs in construction_sites if cs.id == action.construction_site_id),
        None,
    )
    if site is None:
        return "construction site does not exist"
    if site.owner != login:
        return "construction site does not belong to player"
    return None


def check_battle(login, action, game_map, buildings, units, overrides=None):
    loc = game_map.locations.get(action.location_id)
    if loc is None:
        return "location does not exist"
    own_units = []
    for u in units:
        if u.location_id != action.location_id or u.owner != login:
            continue
        st = _stats.resolve_unit_stats(u.type, login=u.owner, object_id=u.id, overrides=overrides)
        if has_tag(st, TAG_CAN_FIGHT):
            own_units.append(u)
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
        return _check_battle_against(
            login, action.target_login, action.location_id,
            buildings, units, overrides,
        )
    if len(enemies) == 1:
        return _check_battle_against(
            login, enemies[0], action.location_id,
            buildings, units, overrides,
        )
    if len(enemies) > 1:
        return "multiple enemies: choose target_login"
    if neutral_buildings:
        own_power, enemy_power = power_against(
            login, None, action.location_id, buildings, units, overrides
        )
        if own_power < enemy_power:
            return "own power is less than enemy power"
        return None
    return "no enemy objects at this location"
def _route_is_valid(unit, source_loc, target_loc, route, unit_range, game_map) -> str | None:
    if not route:
        return "route is empty"
    prev = source_loc
    for loc_id in route:
        loc = game_map.locations.get(loc_id)
        if loc is None:
            return f"route location does not exist: {loc_id}"
        dist = math.hypot(prev.x - loc.x, prev.y - loc.y)
        if dist > unit_range:
            return f"route step exceeds range: {prev.id} -> {loc.id}"
        prev = loc
    if route[-1] != target_loc.id:
        return "route does not end at target location"
    return None
def _check_battle_against(login, target, location_id, buildings, units, overrides):
    own_power, enemy_power = power_against(
        login, target, location_id, buildings, units, overrides
    )
    if own_power < enemy_power:
        return "own power is less than enemy power"
    if own_power == enemy_power:
        target_units = [
            u for u in units
            if u.location_id == location_id and u.owner == target
        ]
        if not target_units:
            return "tie without enemy units: battle not allowed"
    return None
def check_demolish(login, action, buildings, units, construction_sites=None):
    if action.target_kind == "building":
        b = next((b for b in buildings if b.id == action.target_id), None)
        if b is None:
            return "building does not exist"
        if b.owner != login:
            return "building does not belong to player"
        return None
    if action.target_kind == "unit":
        u = next((u for u in units if u.id == action.target_id), None)
        if u is None:
            return "unit does not exist"
        if u.owner != login:
            return "unit does not belong to player"
        return None
    return "unknown target kind"
def _option_matches(
    login,
    option,
    loc,
    game_map,
    buildings,
    units,
    overrides,
    construction_sites,
    in_zone=None,
):
    from domain.logistics import location_in_logistics_zone

    groups = _stats.load_defaults().get("tag_groups", {})
    allowed = expand_names(option.get("buildable_on", []), groups)
    if loc.type not in allowed:
        return False

    if option.get("require_own_object", True):
        if not _has_own_object(login, loc.id, buildings, units):
            return False

    if "min_builder_level" in option:
        min_level = int(option.get("min_builder_level", 0) or 0)
        has_builder = False
        for u in units:
            if u.owner != login or u.location_id != loc.id:
                continue
            ust = _stats.resolve_unit_stats(
                u.type, login=u.owner, object_id=u.id, overrides=overrides
            )
            if int(ust.get("builder_level", 0) or 0) >= min_level:
                has_builder = True
                break
        if not has_builder:
            return False

    for req in expand_names(option.get("requires", []), groups):
        if req == LOGISTICS_ZONE_REQUIREMENT:
            if in_zone is None:
                in_zone, _connected = location_in_logistics_zone(
                    login, loc.id, game_map, buildings, units, overrides
                )
            if not in_zone:
                return False
            continue
        if not _has_own_type(login, loc.id, req, buildings, units, overrides):
            return False

    for nw in expand_names(option.get("not_with", []), groups):
        if _has_own_type(login, loc.id, nw, buildings, units, overrides):
            return False
        if construction_sites:
            for cs in construction_sites:
                if (
                    cs.owner == login
                    and cs.location_id == loc.id
                    and cs.target_kind == "building"
                    and cs.type_name == nw
                ):
                    return False

    replace = expand_names(option.get("replace", []), groups)
    if replace:
        has_target = any(
            b.location_id == loc.id and b.owner == login and b.type in replace
            for b in buildings
        ) or any(
            u.location_id == loc.id and u.owner == login and u.type in replace
            for u in units
        )
        if not has_target:
            return False

    return True
def select_build_option(
    login,
    building_type,
    location_id,
    game_map,
    buildings,
    units,
    overrides=None,
    construction_sites=None,
    option_index=None,
):
    loc = game_map.locations.get(location_id)
    if loc is None:
        return None
    st = _stats.resolve_building_stats(building_type, login=login, overrides=overrides)
    options = st.get("build_options") or []
    if option_index is not None:
        if 0 <= option_index < len(options):
            if _option_matches(
                login, options[option_index], loc, game_map,
                buildings, units, overrides, construction_sites,
            ):
                return option_index
        return None
    for idx, opt in enumerate(options):
        if _option_matches(
            login, opt, loc, game_map,
            buildings, units, overrides, construction_sites,
        ):
            return idx
    return None
