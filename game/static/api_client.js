// static/api_client.js
import { state } from "./state.js";

export async function fetchView(turn = null) {
  const base = `/game/${state.view.session_id}/view`;
  const url = turn != null ? `${base}?turn=${encodeURIComponent(turn)}` : base;
  const r = await fetch(url, { credentials: "same-origin" });
  if (!r.ok) throw new Error("view fetch failed");
  return await r.json();
}

export async function saveDraft(actions) {
  const r = await fetch(`/game/${state.view.session_id}/draft`, {
    method: "POST",
    credentials: "same-origin",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ actions }),
  });
  if (!r.ok) throw new Error("draft save failed");
  return await r.json();
}