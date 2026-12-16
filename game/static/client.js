// static/client.js
import { initState, state } from "./state.js";
import { fetchView } from "./api_client.js";
import { renderAll } from "./map_render.js";
import { bindInteractions } from "./interaction.js";
import { bindResourcePanel } from "./resource_panel.js";
import { bindSaveTurn } from "./save_turn.js";

async function main() {
  const el = document.getElementById("game-view");
  const initial = JSON.parse(el.textContent);
  initState(initial);
  renderAll();
  bindInteractions();
  bindResourcePanel();
  bindSaveTurn();
}

main();