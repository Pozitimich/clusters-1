// static/history_view.js
import { state, initState } from "./state.js";
import { fetchView } from "./api_client.js";
import { renderAll } from "./map_render.js";

function renderBar() {
  const el = document.getElementById("turn-info");
  if (!el) return;
  const current = state.isHistory ? state.viewingTurn : state.view.turn;
  const maxTurn = state.view.turn;
  el.innerHTML = "";
  const prev = document.createElement("button");
  prev.textContent = "‹";
  prev.disabled = current <= 1;
  prev.onclick = () => goTo(current - 1);
  el.appendChild(prev);

  const next = document.createElement("button");
  next.textContent = "›";
  next.disabled = current >= maxTurn;
  next.onclick = () => goTo(current + 1);
  el.appendChild(next);

  const label = document.createElement("span");
  label.textContent = state.isHistory
    ? `Turn ${current} (history)`
    : `Turn ${current}`;
  el.appendChild(label);

  if (state.isHistory) {
    const cur = document.createElement("button");
    cur.textContent = "Current";
    cur.onclick = () => goTo(maxTurn);
    el.appendChild(cur);
  }
}

async function goTo(turn) {
  if (turn === state.view.turn) {
    const fresh = await fetchView();
    initState(fresh);
  } else {
    const hist = await fetchView(turn);
    initState(hist);
  }
  renderAll();
  renderBar();
}

export function bindHistoryView() {
  renderBar();
  window.addEventListener("draft-updated", renderBar);
}
