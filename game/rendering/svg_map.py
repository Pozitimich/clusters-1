# rendering/svg_map.py
from __future__ import annotations

from rendering.view_model import GameViewModel, LocationView

SCALE = 40.0
PAD = 24
_ICON_R = 16

_LOCATION_STYLE = {
    "star": {"fill": "#ffe680", "symbol": "★"},
    "asteroid_field": {"fill": "#b0b0b0", "symbol": "●"},
    "crystal_field": {"fill": "#a0e0ff", "symbol": "◆"},
}


def _px(x: float) -> float:
    return x * SCALE


def _loc_icon(loc: LocationView) -> str:
    cx = _px(loc.x)
    cy = _px(loc.y)
    style = _LOCATION_STYLE.get(loc.type, {"fill": "#cccccc", "symbol": "?"})
    stroke = loc.owner_color or "#888"
    return (
        f'<g class="location" data-location-id="{loc.id}">'
        f'<circle cx="{cx}" cy="{cy}" r="{_ICON_R}" '
        f'fill="{style["fill"]}" fill-opacity="0.35" '
        f'stroke="{stroke}" stroke-width="2"/>'
        f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" '
        f'font-size="12">{style["symbol"]}</text>'
        f'</g>'
    )


def _buildings(loc: LocationView) -> str:
    cx = _px(loc.x)
    cy = _px(loc.y)
    parts = []
    for i, b in enumerate(loc.buildings):
        x = cx - 18 + (i % 3) * 10
        y = cy - 18 - (i // 3) * 10
        fill = "#2e8b57" if b.is_mine else "#8fbc8f"
        parts.append(
            f'<rect class="building" data-building-id="{b.id}" '
            f'x="{x}" y="{y}" width="7" height="7" fill="{fill}"/>'
        )
        if not b.is_mine:
            parts.append(
                f'<text x="{x}" y="{y - 2}" font-size="8" '
                f'fill="{b.owner_color}">{b.owner_letter}</text>'
            )
    return "".join(parts)


def _units(loc: LocationView) -> str:
    cx = _px(loc.x)
    cy = _px(loc.y)
    parts = []
    for i, u in enumerate(loc.units):
        x = cx + 18 + (i % 3) * 10
        y = cy + 18 + (i // 3) * 10
        fill = "#1e90ff" if u.is_mine else "#87cefa"
        parts.append(
            f'<circle class="unit" data-unit-id="{u.id}" '
            f'cx="{x}" cy="{y}" r="4" fill="{fill}"/>'
        )
        if not u.is_mine:
            parts.append(
                f'<text x="{x}" y="{y - 6}" font-size="8" '
                f'fill="{u.owner_color}">{u.owner_letter}</text>'
            )
    return "".join(parts)


def _construction_sites(loc: LocationView) -> str:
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
    inner = []
    for loc in view.locations:
        inner.append(_loc_icon(loc))
        inner.append(_owner_letter(loc))
        inner.append(_buildings(loc))
        inner.append(_units(loc))
        inner.append(_construction_sites(loc))
    body = "".join(inner)
    return (
        f'<svg class="map" width="100%" height="100%" '
        f'viewBox="{-PAD} {-PAD} {w + 2*PAD} {h + 2*PAD}" '
        f'preserveAspectRatio="xMidYMid meet" '
        f'xmlns="http://www.w3.org/2000/svg">'
        f'{body}'
        f'</svg>'
    )
