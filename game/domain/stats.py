from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

_DEFAULTS_PATH = Path(__file__).resolve().parent.parent / "config" / "defaults.json"
_defaults_cache: dict[str, Any] | None = None


def load_defaults(path: Path | None = None) -> dict[str, Any]:
    global _defaults_cache
    if path is None and _defaults_cache is not None:
        return _defaults_cache
    p = path or _DEFAULTS_PATH
    data = json.loads(p.read_text(encoding="utf-8"))
    if path is None:
        _defaults_cache = data
    return data


def reload_defaults() -> dict[str, Any]:
    global _defaults_cache
    _defaults_cache = None
    return load_defaults()


def _is_default_marker(value: Any) -> bool:
    return value == "@default"


def _merge_tags(base: dict[str, Any], upper: dict[str, Any]) -> list[str]:
    base_tags = list(base.get("tags", []))
    if "tags" not in upper:
        return base_tags
    upper_tags = list(upper.get("tags", []))
    inherit = upper.get("inherit_tags", True)
    if inherit:
        out = list(base_tags)
        for t in upper_tags:
            if t not in out:
                out.append(t)
        return out
    return upper_tags


def deep_merge_stats(lower: dict[str, Any], upper: dict[str, Any]) -> dict[str, Any]:
    result = copy.deepcopy(lower)
    for key, value in upper.items():
        if _is_default_marker(value):
            continue
        if key == "tags":
            result["tags"] = _merge_tags(result, upper)
            continue
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = deep_merge_stats(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    result.pop("inherit_tags", None)
    return result


def _layers_for(kind: str, type_name: str, login: str | None,
                object_id: str | None, overrides: dict[str, Any]) -> list[dict[str, Any]]:
    layers: list[dict[str, Any]] = []
    all_players = overrides.get("all_players", {}) or {}
    all_layer = all_players.get(kind, {}).get(type_name)
    if isinstance(all_layer, dict):
        layers.append(all_layer)
    if login is not None:
        player_layer = (
            (overrides.get("players", {}) or {})
            .get(login, {})
            .get(kind, {})
            .get(type_name)
        )
        if isinstance(player_layer, dict):
            layers.append(player_layer)
    if object_id is not None:
        obj_layer = (overrides.get("objects", {}) or {}).get(object_id)
        if isinstance(obj_layer, dict):
            layers.append(obj_layer)
    return layers


def unit_stats(type_name: str) -> dict[str, Any]:
    return copy.deepcopy(load_defaults().get("units", {}).get(type_name, {}))


def building_stats(type_name: str) -> dict[str, Any]:
    return copy.deepcopy(load_defaults().get("buildings", {}).get(type_name, {}))


def location_stats(type_name: str) -> dict[str, Any]:
    return copy.deepcopy(load_defaults().get("locations", {}).get(type_name, {}))


def resource_stats(name: str) -> dict[str, Any]:
    return copy.deepcopy(load_defaults().get("resources", {}).get(name, {}))


def resolve_unit_stats(
    type_name: str,
    login: str | None = None,
    object_id: str | None = None,
    overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    base = unit_stats(type_name)
    for layer in _layers_for("units", type_name, login, object_id, overrides or {}):
        base = deep_merge_stats(base, layer)
    base.pop("inherit_tags", None)
    return base


def resolve_building_stats(
    type_name: str,
    login: str | None = None,
    object_id: str | None = None,
    overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    base = building_stats(type_name)
    for layer in _layers_for("buildings", type_name, login, object_id, overrides or {}):
        base = deep_merge_stats(base, layer)
    base.pop("inherit_tags", None)
    return base


def resolve_location_stats(
    type_name: str,
    login: str | None = None,
    overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    base = location_stats(type_name)
    for layer in _layers_for("locations", type_name, login, None, overrides or {}):
        base = deep_merge_stats(base, layer)
    base.pop("inherit_tags", None)
    return base


def resolve_resource_stats(
    name: str,
    login: str | None = None,
    overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    base = resource_stats(name)
    for layer in _layers_for("resources", name, login, None, overrides or {}):
        base = deep_merge_stats(base, layer)
    base.pop("inherit_tags", None)
    return base


def resource_score_weight(name: str, login: str | None = None,
                          overrides: dict[str, Any] | None = None) -> int:
    st = resolve_resource_stats(name, login=login, overrides=overrides)
    return int(st.get("score_weight", 0))


def logistics_radius() -> float:
    return float(load_defaults().get("logistics", {}).get("radius", 4.0))


def start_loadout() -> dict[str, Any]:
    return copy.deepcopy(load_defaults().get("start_loadout", {}))


def location_types() -> list[str]:
    return list(load_defaults().get("locations", {}).keys())


def resource_types() -> list[str]:
    return list(load_defaults().get("resources", {}).keys())


def building_types() -> list[str]:
    return list(load_defaults().get("buildings", {}).keys())


def unit_types() -> list[str]:
    return list(load_defaults().get("units", {}).keys())


def tags_for(stats: dict[str, Any]) -> list[str]:
    return list(stats.get("tags", []))
