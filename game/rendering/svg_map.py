# rendering/svg_map.py
from __future__ import annotations

from rendering.view_model import GameViewModel, LocationView

SCALE = 40.0
PAD = 24
_ICON_R = 16

_DEFAULT_LOCATION_RENDER = {"fill": "#cccccc", "symbol": "?"}
_DEFAULT_BUILDING_COLOR = "#2e8b57"
_DEFAULT_UNIT_COLOR = "#1e90ff"


def _px(x: float) -> float:
    return x * SCALE


def _location_render(rules, loc_type: str) -> dict:
    loc = (rules.locations or {}).get(loc_type) or {}
    return loc.get("render") or _DEFAULT_LOCATION_RENDER


def _building_color(rules, type_name: str) -> str:
    b = (rules.buildings or {}).get(type_name) or {}
    return (b.get("render") or {}).get("color") or _DEFAULT_BUILDING_COLOR


def _unit_color(rules, type_name: str) -> str:
    u = (rules.units or {}).get(type_name) or {}
    return (u.get("render") or {}).get("color") or _DEFAULT_UNIT_COLOR


def _loc_icon(loc: LocationView, rules) -> str:
    cx = _px(loc.x)
    cy = _px(loc.y)
    style = _location_render(rules, loc.type)
    stroke = loc.owner_color or "#888"
    return (
        f'<g class="location" data-location-id="{loc.id}">'
        f'<circle cx="{cx}" cy="{cy}" r="{_ICON_R}" '
        f'fill="{style.get("fill", "#cccccc")}" fill-opacity="0.35" '
        f'stroke="{stroke}" stroke-width="2"/>'
        f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" '
        f'font-size="12">{style.get("symbol", "?")}</text>'
        f'</g>'
    )


def _buildings(loc: LocationView, rules) -> str:
    cx = _px(loc.x)
    cy = _px(loc.y)
    parts = []
    for i, b in enumerate(loc.buildings):
        x = cx - 18 + (i % 3) * 10
        y = cy - 18 - (i // 3) * 10
        color = _building_color(rules, b.type)
        opacity = "1" if b.is_mine else "0.6"
        parts.append(
            f'<rect class="building" data-building-id="{b.id}" '
            f'x="{x}" y="{y}" width="7" height="7" '
            f'fill="{color}" fill-opacity="{opacity}"/>'
        )
        if not b.is_mine:
            parts.append(
                f'<text x="{x}" y="{y - 2}" font-size="8" '
                f'fill="{b.owner_color}">{b.owner_letter}</text>'
            )
    return "".join(parts)


def _units(loc: LocationView, rules) -> str:
    cx = _px(loc.x)
    cy = _px(loc.y)
    parts = []
    for i, u in enumerate(loc.units):
        x = cx + 18 + (i % 3) * 10
        y = cy + 18 + (i // 3) * 10
        color = _unit_color(rules, u.type)
        opacity = "1" if u.is_mine else "0.6"
        parts.append(
            f'<circle class="unit" data-unit-id="{u.id}" '
            f'cx="{x}" cy="{y}" r="4" '
            f'fill="{color}" fill-opacity="{opacity}"/>'
        )
        if not u.is_mine:
            parts.append(
                f'<text x="{x}" y="{y - 6}" font-size="8" '
                f'fill="{u.owner_color}">{u.owner_letter}</text>'
            )
    return "".join(parts)


def _construction_sites(loc: LocationView, rules) -> str:
    cx = _px(loc.x)
    cy = _px(loc.y)
    parts = []
    for i, c in enumerate(loc.construction_sites):
        x = cx - 18 + (i % 3) * 10
        y = cy + 18 + (i // 3) * 10
        parts.append(
            f'<rect class="construction-site" data-site-id="{c.id}" '
            f'x="{x}" y="{y}" width="7" height="7" fill="#ffd700"/>'
        )
        if not c.is_mine:
            parts.append(
                f'<text x="{x}" y="{y - 2}" font-size="8" '
                f'fill="{c.owner_color}">{c.owner_letter}</text>'
            )
    return "".join(parts)


def _owner_letter(loc: LocationView) -> str:
    if loc.owner_letter is None:
        return ""
    cx = _px(loc.x)
    cy = _px(loc.y)
    return (
        f'<text x="{cx}" y="{cy - _ICON_R - 4}" text-anchor="middle" '
        f'font-size="12" fill="{loc.owner_color}">{loc.owner_letter}</text>'
    )


def render_svg_map(view: GameViewModel) -> str:
    w = view.map_width * SCALE
    h = view.map_height * SCALE
    rules = view.rules
    inner = []
    for loc in view.locations:
        inner.append(_loc_icon(loc, rules))
        inner.append(_owner_letter(loc))
        inner.append(_buildings(loc, rules))
        inner.append(_units(loc, rules))
        inner.append(_construction_sites(loc, rules))
    body = "".join(inner)
    return (
        f'<svg class="map" width="100%" height="100%" '
        f'viewBox="{-PAD} {-PAD} {w + 2*PAD} {h + 2*PAD}" '
        f'preserveAspectRatio="xMidYMid meet" '
        f'xmlns="http://www.w3.org/2000/svg">'
        f'{body}'
        f'</svg>'
    )
