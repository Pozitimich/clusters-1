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


def _has_any_building_at(
    location_id: str,
    buildings: list[Building],
    owner: str | None = None,
) -> bool:
    if owner is None:
        return any(b.location_id == location_id for b in buildings)
    return any(b.location_id == location_id and b.owner == owner for b in buildings)


def _has_foreign_building(
    login: str,
    location_id: str,
    buildings: list[Building],
) -> bool:
    return any(
        b.location_id == location_id and b.owner != login for b in buildings
    )


def _has_own_building_of_type(
    login: str,
    location_id: str,
    building_type: BuildingType,
    buildings: list[Building],
) -> bool:
    return any(
        b.owner == login
        and b.location_id == location_id
        and b.type is building_type
        for b in buildings
    )


def _has_own_shipyard(
    login: str,
    location_id: str,
    buildings: list[Building],
) -> bool:
    return _has_own_building_of_type(
        login, location_id, BuildingType.SHIPYARD, buildings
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
            enemy += p   # сюда попадут и нейтральные (owner None)
    for b in buildings:
        if b.location_id != location_id:
            continue
        p = GameRules.BUILDING_POWER.get(b.type.value, 0)
        if b.owner == login:
            own += p
        else:
            enemy += p   # нейтральные тоже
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
        elif target_login is None:
            pass  # нейтральных юнитов не бывает
        elif u.owner == target_login:
            enemy += p
    for b in buildings:
        if b.location_id != location_id:
            continue
        p = GameRules.BUILDING_POWER.get(b.type.value, 0)
        if b.owner == login:
            own += p
        elif target_login is None and b.owner is None or b.owner == target_login:
            enemy += p
    return own, enemy


def owners_on_location(location_id: str, buildings, units) -> list[str]:
    """Все логины, у которых есть объекты на локации (кроме ничьих)."""
    owners = set()
    for u in units:
        if u.location_id == location_id and u.owner is not None:
            owners.add(u.owner)
    for b in buildings:
        if b.location_id == location_id and b.owner is not None:
            owners.add(b.owner)
    return sorted(owners)


def _has_own_object(login: str, location_id: str, buildings, units) -> bool:
    return any(
        u.location_id == location_id and u.owner == login for u in units
    ) or any(
        b.location_id == location_id and b.owner == login for b in buildings
    )


def check_build_building(
    login: str,
    action: BuildBuildingAction,
    game_map: GameMap,
    buildings: list[Building],
    units: list[Unit],
) -> str | None:
    loc = game_map.locations.get(action.location_id)
    if loc is None:
        return "location does not exist"

    allowed = GameRules.BUILDABLE_BUILDINGS.get(loc.type.value, set())
    if action.building_type.value not in allowed:
        return f"building {action.building_type.value} not allowed on {loc.type.value}"

    if _has_own_building_of_type(
        login, action.location_id, action.building_type, buildings
    ):
        return "building of this type already exists at this location"

    if _has_foreign_building(login, action.location_id, buildings):
        return "foreign buildings present at this location"

    if not _has_own_object(login, action.location_id, buildings, units):
        return "no own object at this location"

    own_power, enemy_power = side_power(
        login, action.location_id, buildings, units
    )
    if own_power < enemy_power:
        return "own power is less than enemy power"

    return None


def check_produce_unit(
    login: str,
    action: ProduceUnitAction,
    game_map: GameMap,
    buildings: list[Building],
    construction_sites: list[ConstructionSite],
) -> str | None:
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


def check_move_unit(
    login: str,
    action: MoveUnitAction,
    game_map: GameMap,
    units: list[Unit],
    drafts_with_moves: set[str],
) -> str | None:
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
    dist = math.hypot(source.x - target.x, source.y - target.y)
    if dist > GameRules.SCOUT_RANGE:
        return f"target is too far ({dist:.2f} > {GameRules.SCOUT_RANGE})"
    return None


def check_cancel_construction(
    login: str,
    action: CancelConstructionAction,
    construction_sites: list[ConstructionSite],
    current_turn: int,
) -> str | None:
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


def check_battle(
    login: str,
    action: BattleAction,
    game_map: GameMap,
    buildings: list[Building],
    units: list[Unit],
) -> str | None:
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