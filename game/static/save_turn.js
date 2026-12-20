// static/save_turn.js
import { state, initState } from "./state.js";
import { saveDraft, fetchView } from "./api_client.js";
import { renderAll } from "./map_render.js";

export function bindSaveTurn() {
  const btn = document.getElementById("save-turn");
  if (!btn) return;
  if (state.isHistory) {
    btn.disabled = true;
    btn.style.display = "none";
  }
  btn.addEventListener("click", async () => {
    btn.disabled = true;
    try {
      const actions = state.draft.map((a) => normalizeForServer(a));
      const result = await saveDraft(actions);
      if (!result.ok) {
        alert("Save failed");
        return;
      }
      // Если ход не изменился — view не перезапрашиваем: состояние то же,
      // меняется только черновик. Иначе (автоход) — забираем свежий view.
      if (result.turn !== state.view.turn || result.status !== state.view.status) {
        const fresh = await fetchView();
        initState(fresh);
      }
      renderAll();
    } catch (e) {
      console.error(e);
      alert("Save failed");
    } finally {
      btn.disabled = false;
    }
  });
}

function normalizeForServer(a) {
  if (a.kind === "build_building") {
    const out = { kind: "build_building", location_id: a.location_id, building_type: a.type_name };
    if (a.option_index !== undefined && a.option_index !== null) {
      out.option_index = a.option_index;
    }
    return out;
  }
  if (a.kind === "produce_unit") {
    return { kind: "produce_unit", location_id: a.location_id, unit_type: a.type_name };
  }
  if (a.kind === "move_unit") {
    return {
      kind: "move_unit",
      unit_id: a.unit_id,
      target_location_id: a.target_location_id,
      route: a.route || [],
    };
  }
  if (a.kind === "cancel_construction") {
    return { kind: "cancel_construction", construction_site_id: a.construction_site_id };
  }
  if (a.kind === "battle") {
    return {
      kind: "battle",
      location_id: a.location_id,
      target_login: a.target_login || null,
    };
  }
  if (a.kind === "demolish") {
    return {
      kind: "demolish",
      target_kind: a.target_kind,
      target_id: a.target_id,
    };
  }
  return a;
}