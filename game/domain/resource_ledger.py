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
def action_cost(action: Action, overrides: dict | None = None, location_buildings: list[Building] | None = None, location_units: list[Unit] | None = None, game_map=None, login: str | None = None, buildings: list[Building] | None = None, units: list[Unit] | None = None, construction_sites=None) -> dict[str, int]:
    if isinstance(action, ProduceUnitAction):
        st = _stats.resolve_unit_stats(action.unit_type, overrides=overrides)
        return dict(st.get("cost", {}))
    if not isinstance(action, BuildBuildingAction):
        return {}
    st = _stats.resolve_building_stats(action.building_type, overrides=overrides)
    options = st.get("build_options") or []
    idx = action.option_index
    if idx is not None and 0 <= idx < len(options):
        return dict(options[idx].get("cost", {}))
    if idx is None and game_map is not None and login is not None:
        from domain.validation_rules import select_build_option
        found = select_build_option(
            login, action.building_type, action.location_id, game_map,
            buildings or [], units or [], overrides, construction_sites,
            option_index=None,
        )
        if found is not None:
            return dict(options[found].get("cost", {}))
    if options:
        return dict(options[0].get("cost", {}))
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
        for name, amount in action_cost(
            action, overrides, loc_buildings, loc_units,
            game_map=game_map, login=login, buildings=buildings,
            units=units, construction_sites=None,
        ).items():
            spent[name] = spent.get(name, 0) + amount
    return ResourceProjection(
        current=dict(current_resources),
        income=income,
        spent=spent,
    )
