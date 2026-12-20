from __future__ import annotations

from dataclasses import dataclass, field

from domain import stats as _stats
from domain.logistics import location_in_logistics_zone
from domain.models import (
    Action,
    BuildBuildingAction,
    Building,
    GameMap,
    ProduceUnitAction,
    Unit,
)
from domain.tags import TAG_EXTRACTOR, TAG_INCOME_SOURCE, expand_names, has_tag


@dataclass
class ResourceProjection:
    current: dict[str, int] = field(default_factory=dict)
    income: dict[str, int] = field(default_factory=dict)
    spent: dict[str, int] = field(default_factory=dict)

    def _names(self) -> set[str]:
        return set(self.current) | set(self.income) | set(self.spent)

    def expected(self, name: str) -> int:
        return (
            self.current.get(name, 0)
            + self.income.get(name, 0)
            - self.spent.get(name, 0)
        )

    @property
    def valid(self) -> bool:
        return all(self.expected(name) >= 0 for name in self._names())


def compute_income(
    login: str,
    buildings: list[Building],
    game_map: GameMap,
    units: list[Unit] | None = None,
    overrides: dict | None = None,
) -> dict[str, int]:
    income: dict[str, int] = {}
    for b in buildings:
        if b.owner != login:
            continue
        st = _stats.resolve_building_stats(
            b.type, login=b.owner, object_id=b.id, overrides=overrides
        )
        if not has_tag(st, TAG_INCOME_SOURCE):
            continue
        flat = st.get("income") or {}
        for name, amount in flat.items():
            income[name] = income.get(name, 0) + amount
        if has_tag(st, TAG_EXTRACTOR):
            in_zone, connected = location_in_logistics_zone(
                login, b.location_id, game_map, buildings, units, overrides
            )
            if not (in_zone and connected):
                continue
            loc = game_map.locations.get(b.location_id)
            if loc is None:
                continue
            by_loc = st.get("income_by_location", {})
            inc = by_loc.get(loc.type, {})
            for name, amount in inc.items():
                income[name] = income.get(name, 0) + amount
    return income
def action_cost(action: Action, overrides: dict | None = None, location_buildings: list[Building] | None = None, location_units: list[Unit] | None = None) -> dict[str, int]:
    if isinstance(action, BuildBuildingAction):
        name = action.building_type
        st = _stats.resolve_building_stats(name, overrides=overrides)
    elif isinstance(action, ProduceUnitAction):
        name = action.unit_type
        st = _stats.resolve_unit_stats(name, overrides=overrides)
    else:
        return {}
    groups = _stats.load_defaults().get("tag_groups", {})
    replaces = expand_names(st.get("replaces") or [], groups)
    if replaces:
        rc = st.get("replace_cost")
        if rc:
            for b in location_buildings or []:
                if b.type in replaces:
                    return dict(rc)
            for u in location_units or []:
                if u.type in replaces:
                    return dict(rc)
    return dict(st.get("cost", {}))
def project_resources(
    login: str,
    current_resources: dict[str, int],
    actions: list[Action],
    buildings: list[Building],
    game_map: GameMap,
    units: list[Unit] | None = None,
    overrides: dict | None = None,
) -> ResourceProjection:
    income = compute_income(login, buildings, game_map, units, overrides)
    spent: dict[str, int] = {}
    for action in actions:
        loc_buildings = None
        loc_units = None
        if isinstance(action, BuildBuildingAction):
            loc_buildings = [
                b for b in buildings
                if b.location_id == action.location_id and b.owner == login
            ]
            loc_units = [
                u for u in (units or [])
                if u.location_id == action.location_id and u.owner == login
            ]
        for name, amount in action_cost(action, overrides, loc_buildings, loc_units).items():
            spent[name] = spent.get(name, 0) + amount
    return ResourceProjection(
        current=dict(current_resources),
        income=income,
        spent=spent,
    )
