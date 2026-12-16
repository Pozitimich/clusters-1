# rendering/resource_panel.py
from __future__ import annotations

from rendering.view_model import PlayerView


def render_resource_panel(player: PlayerView) -> str:
    """
    Панель ресурсов: для каждого ресурса — итог, (+доход), (-затраты).
    """
    m = player.metal
    c = player.crystals
    return (
        f'<div class="resource-panel">'
        f'<div class="resource metal">'
        f'<span class="name">Metal</span>'
        f'<span class="expected">{m.expected}</span>'
        f'<span class="income">(+{m.income})</span>'
        f'<span class="spent">(-{m.spent})</span>'
        f'</div>'
        f'<div class="resource crystals">'
        f'<span class="name">Crystals</span>'
        f'<span class="expected">{c.expected}</span>'
        f'<span class="income">(+{c.income})</span>'
        f'<span class="spent">(-{c.spent})</span>'
        f'</div>'
        f'</div>'
    )