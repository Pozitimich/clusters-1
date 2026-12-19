import { state } from "./state.js";
import { projection } from "./validation.js";
import { resourceRender } from "./rules.js";

function render() {
  const panel = document.querySelector(".resource-panel");
  if (panel) {
    const p = projection();
    const parts = [];
    for (const [name, rv] of Object.entries(p)) {
      const rr = resourceRender(name);
      parts.push(`
        <div class="resource" data-resource="${name}">
          <span class="name">${rr.name || name}</span>
          <span class="expected">${rv.expected}</span>
          <span class="income">(+${rv.income})</span>
          <span class="spent">(-${rv.spent})</span>
        </div>
      `);
    }
    panel.innerHTML = parts.join("");
  }
  const turnEl = document.getElementById("turn-info");
  if (turnEl) turnEl.textContent = `Turn: ${state.view.turn}`;
}

export function bindResourcePanel() {
  window.addEventListener("draft-updated", render);
  render();
}
