# domain/battle.py
from __future__ import annotations

from dataclasses import dataclass, field

from domain.game_rules import GameRules
from domain.models import Building, Unit
from domain.validation_rules import power_against, side_power


@dataclass
class BattleResult:
    winner: str | None                      # None при ничье
    destroyed_units: list[str] = field(default_factory=list)
    buildings_to_new_owner: dict[str, str] = field(default_factory=dict)


def _sort_units_by_score(units: list[Unit]) -> list[Unit]:
    # «Победные очки» — вес в SCORE_WEIGHTS по типу.
    return sorted(units, key=lambda u: GameRules.SCORE_WEIGHTS.get(u.type.value, 0))


def _mark_losses(units: list[Unit], x: int) -> list[str]:
    """
    Идём по юнитам, отсортированным по возрастанию очков;
    если x >= сила юнита — юнит помечается, x -= сила; иначе пропускаем.
    Возвращает список id помеченных юнитов.
    """
    marked: list[str] = []
    remaining = x
    for u in _sort_units_by_score(units):
        p = GameRules.UNIT_POWER.get(u.type.value, 0)
        if remaining >= p and p > 0:
            marked.append(u.id)
            remaining -= p
        if remaining <= 0:
            break
    return marked


def resolve_battle(
    login_a: str,
    login_b: str,
    location_id: str,
    buildings: list[Building],
    units: list[Unit],
) -> BattleResult:
    """
    Бой между login_a и login_b на локации.
    Здания других владельцев (не A/B) не трогаются.
    Ничьи здания (owner None) при победе переходят победителю.
    """
    power_a, power_b = power_against(
        login_a, login_b, location_id, buildings, units
    )
    units_a = [u for u in units if u.location_id == location_id and u.owner == login_a]
    units_b = [u for u in units if u.location_id == location_id and u.owner == login_b]
    buildings_a = [b for b in buildings if b.location_id == location_id and b.owner == login_a]
    buildings_b = [b for b in buildings if b.location_id == location_id and b.owner == login_b]
    neutral_buildings = [b for b in buildings if b.location_id == location_id and b.owner is None]

    result = BattleResult(winner=None)

    if power_a > power_b:
        result.winner = login_a
        result.destroyed_units.extend(u.id for u in units_b)
        for b in buildings_b + neutral_buildings:
            result.buildings_to_new_owner[b.id] = login_a
        x = power_b // 2
        result.destroyed_units.extend(_mark_losses(units_a, x))
    elif power_b > power_a:
        result.winner = login_b
        result.destroyed_units.extend(u.id for u in units_a)
        for b in buildings_a + neutral_buildings:
            result.buildings_to_new_owner[b.id] = login_b
        x = power_a // 2
        result.destroyed_units.extend(_mark_losses(units_b, x))
    else:
        x_a = power_b // 2
        x_b = power_a // 2
        result.destroyed_units.extend(_mark_losses(units_a, x_a))
        result.destroyed_units.extend(_mark_losses(units_b, x_b))

    return result