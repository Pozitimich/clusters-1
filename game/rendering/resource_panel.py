from __future__ import annotations

from rendering.view_model import PlayerView


def render_resource_panel(player: PlayerView) -> str:
    parts = []
    for name, rv in player.resources.items():
        parts.append(
            f'<div class="resource" data-resource="{name}">'
            f'<span class="name">{name}</span>'
            f'<span class="expected">{rv.expected}</span>'
            f'<span class="income">(+{rv.income})</span>'
            f'<span class="spent">(-{rv.spent})</span>'
            f'</div>'
        )
    return f'<div class="resource-panel">{"".join(parts)}</div>'
