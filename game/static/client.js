// static/client.js
import { initState } from "./state.js";
import { renderAll } from "./map_render.js";
import { bindInteractions } from "./interaction.js";
import { bindResourcePanel } from "./resource_panel.js";
import { bindSaveTurn } from "./save_turn.js";
import { bindMapView } from "./map_view.js";
import { bindLogisticsToggle } from "./logistics_view.js";
import { bindHistoryView } from "./history_view.js";

async function main() {
  const el = document.getElementById("game-view");
  const initial = JSON.parse(el.textContent);
  initState(initial);
  renderAll();
  bindInteractions();
  bindResourcePanel();
  bindSaveTurn();
  bindMapView();
  bindLogisticsToggle();
  bindHistoryView();
}

main();
