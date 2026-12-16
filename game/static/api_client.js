// static/api_client.js
import { state } from "./state.js";

export async function fetchView() {
  const r = await fetch(`/game/${state.view.session_id}/view`, {
    credentials: "same-origin",
  });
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