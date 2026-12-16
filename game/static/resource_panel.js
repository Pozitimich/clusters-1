// static/resource_panel.js
import { state } from "./state.js";
import { projection } from "./validation.js";

function render() {
  const panel = document.querySelector(".resource-panel");
  if (panel) {
    const p = projection();
    panel.innerHTML = `
      <div class="resource metal">
        <span class="name">Metal</span>
        <span class="expected">${p.metal.expected}</span>
        <span class="income">(+${p.metal.income})</span>
        <span class="spent">(-${p.metal.spent})</span>
      </div>
      <div class="resource crystals">
        <span class="name">Crystals</span>
        <span class="expected">${p.crystals.expected}</span>
        <span class="income">(+${p.crystals.income})</span>
        <span class="spent">(-${p.crystals.spent})</span>
      </div>
    `;
  }
  const turnEl = document.getElementById("turn-info");
  if (turnEl) turnEl.textContent = `Turn: ${state.view.turn}`;
}

export function bindResourcePanel() {
  window.addEventListener("draft-updated", render);
  render();
}