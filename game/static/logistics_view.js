// static/logistics_view.js
import { state, setLogisticsMode } from "./state.js";
import { renderAll } from "./map_render.js";

const MODES = ["off", "r1", "r2"];

function labelFor(mode) {
  if (mode === "off") return "Logistics: off";
  if (mode === "r1") return "Logistics: R1";
  return "Logistics: R2";
}

export function bindLogisticsToggle() {
  const btn = document.getElementById("toggle-logistics");
  if (!btn) return;
  btn.textContent = labelFor(state.logisticsMode);
  btn.addEventListener("click", () => {
    const idx = MODES.indexOf(state.logisticsMode);
    const next = MODES[(idx + 1) % MODES.length];
    setLogisticsMode(next);
    btn.textContent = labelFor(next);
    renderAll();
  });
}