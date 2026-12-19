from __future__ import annotations

import json
from string import Template

from rendering.resource_panel import render_resource_panel
from rendering.svg_map import render_svg_map
from rendering.view_model import GameViewModel

_PAGE_TEMPLATE = Template("""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>Cosmic Clusters — $session_id — $login</title>
<style>
body { margin: 0; font-family: sans-serif; display: flex; height: 100vh; }
.map-pane { flex: 1; overflow: hidden; position: relative; display: flex; }
.map-pane svg.map { width: 100%; height: 100%; display: block; }
.side-pane { width: 320px; padding: 8px; border-left: 1px solid #ccc; box-sizing: border-box; }
.turn-info { font-weight: bold; margin-bottom: 8px; }
.resource-panel { display: flex; gap: 12px; }
.resource span { margin-left: 4px; }
#context-menu { position: fixed; background: #fff; border: 1px solid #999;
  padding: 4px; display: none; z-index: 10; }
#context-menu .menu-item { cursor: pointer; padding: 2px 6px; }
#context-menu .menu-item:hover { background: #eee; }
#context-menu .menu-item.disabled { color: #999; cursor: default; }
#save-turn { margin-top: 12px; }
#toggle-logistics { margin-top: 8px; }
</style>
</head>
<body>
<div class="map-pane">
$svg
<div id="context-menu"></div>
</div>
<div class="side-pane">
<div class="turn-info" id="turn-info">Turn: $turn</div>
$resource_panel
<button id="save-turn">Save turn</button>
<button id="toggle-logistics">Show logistics</button>
</div>
<script type="application/json" id="game-view">$view_json</script>
<script type="module" src="/static/client.js"></script>
</body>
</html>
""")


def _json_for_script(data) -> str:
    raw = json.dumps(data, ensure_ascii=False)
    return raw.replace("</", "<\\/")


def render_page(view: GameViewModel) -> str:
    return _PAGE_TEMPLATE.substitute(
        session_id=view.session_id,
        login=view.player.login,
        turn=view.turn,
        svg=render_svg_map(view),
        resource_panel=render_resource_panel(view.player),
        view_json=_json_for_script(view.to_dict()),
    )
