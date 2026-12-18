// static/logistics_view.js
import { state, setShowLogistics } from "./state.js";
import { renderAll } from "./map_render.js";

export function bindLogisticsToggle() {
  const btn = document.getElementById("toggle-logistics");
  if (!btn) return;
  btn.addEventListener("click", () => {
    setShowLogistics(!state.showLogistics);
    btn.textContent = state.showLogistics ? "Hide logistics" : "Show logistics";
    renderAll();
  });
}
