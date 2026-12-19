from __future__ import annotations

from dataclasses import dataclass, field

from domain import stats as _stats
from domain.models import Building, Unit
from domain.validation_rules import power_against, side_power


@dataclass
class BattleResult:
    winner: str | None
    destroyed_units: list[str] = field(default_factory=list)
    buildings_to_new_owner: dict[str, str] = field(default_factory=dict)


def _sort_units_by_score(units: list[Unit], overrides=None) -> list[Unit]:
    return sorted(
        units,
        key=lambda u: _stats.resolve_unit_stats(
            u.type, login=u.owner, object_id=u.id, overrides=overrides
        ).get("score_weight", 0),
    )
def _mark_losses(units: list[Unit], x: int, overrides=None) -> list[str]:
    marked: list[str] = []
    remaining = x
    for u in _sort_units_by_score(units, overrides):
        st = _stats.resolve_unit_stats(
            u.type, login=u.owner, object_id=u.id, overrides=overrides
        )
        p = st.get("power", 0)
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
    overrides=None,
) -> BattleResult:
    power_a, power_b = power_against(
        login_a, login_b, location_id, buildings, units, overrides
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
        result.destroyed_units.extend(_mark_losses(units_a, x, overrides))
    elif power_b > power_a:
        result.winner = login_b
        result.destroyed_units.extend(u.id for u in units_a)
        for b in buildings_a + neutral_buildings:
            result.buildings_to_new_owner[b.id] = login_b
        x = power_a // 2
        result.destroyed_units.extend(_mark_losses(units_b, x, overrides))
    else:
        x_a = power_b // 2
        x_b = power_a // 2
        result.destroyed_units.extend(_mark_losses(units_a, x_a, overrides))
        result.destroyed_units.extend(_mark_losses(units_b, x_b, overrides))

    return result
