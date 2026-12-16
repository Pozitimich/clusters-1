# rendering/action_menu.py
from __future__ import annotations

from rendering.view_model import ActionDescriptorView


def render_action_menu(actions: list[ActionDescriptorView]) -> str:
    items = "".join(
        f'<li data-kind="{a.kind}" data-location="{a.location_id}" '
        f'data-type="{a.type_name}">{a.label}</li>'
        for a in actions
    )
    return f'<ul class="action-menu">{items}</ul>'