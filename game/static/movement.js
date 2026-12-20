// static/movement.js
import { canMoveUnit, buildRoute, leavesOrphanConstruction } from "./validation.js";
import { rules, defaultUnitRange } from "./rules.js";
import {
  addDraftAction,
  removeMoveForUnit,
  setHoverMoveTarget,
  setPendingMove,
  state,
} from "./state.js";
import { renderAll } from "./map_render.js";

export function startMove(unitId) {
  const loc = state.view.locations.find((l) =>
    l.units.some((u) => u.id === unitId && u.is_mine)
  );
  if (!loc) return;
  removeMoveForUnit(unitId);
  setHoverMoveTarget(null);
  if (state.pendingMove && state.pendingMove.unitId === unitId) {
    setPendingMove(null);
    renderAll();
    return;
  }
  setPendingMove({ unitId, sourceLocationId: loc.id });
  renderAll();
}

export function tryMoveTo(targetLocationId) {
  if (!state.pendingMove) return;
  const { unitId, sourceLocationId } = state.pendingMove;
  if (targetLocationId === sourceLocationId) return;
  if (!canMoveUnit(unitId, targetLocationId)) return;
  if (leavesOrphanConstruction(unitId)) {
    const ok = window.confirm(
      "Этот юнит — последний подходящий строитель. Стройка в его локации остановится. Продолжить?"
    );
    if (!ok) return;
  }
  const srcLoc = state.view.locations.find((l) => l.id === sourceLocationId);
  const unit = srcLoc?.units.find((u) => u.id === unitId);
  const st = unit ? ((rules().units && rules().units[unit.type]) || {}) : {};
  const range = st.range !== undefined ? st.range : defaultUnitRange();
  const targetLoc = state.view.locations.find((l) => l.id === targetLocationId);
  let route = [];
  if (srcLoc && targetLoc) {
    const dist = Math.hypot(srcLoc.x - targetLoc.x, srcLoc.y - targetLoc.y);
    if (dist > range) {
      route = buildRoute(sourceLocationId, targetLocationId, range);
      if (route.length === 0) return;
    }
  }
  addDraftAction({
    kind: "move_unit",
    unit_id: unitId,
    target_location_id: targetLocationId,
    route,
  });
  setPendingMove(null);
  setHoverMoveTarget(null);
  renderAll();
}

export function cancelMove() {
  if (state.pendingMove) {
    removeMoveForUnit(state.pendingMove.unitId);
  }
  setPendingMove(null);
  setHoverMoveTarget(null);
  renderAll();
}
