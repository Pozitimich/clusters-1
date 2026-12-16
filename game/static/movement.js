// static/movement.js
import { canMoveUnit } from "./validation.js";
import {
  addDraftAction,
  removeMoveForUnit,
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
  const { unitId } = state.pendingMove;
  if (!canMoveUnit(unitId, targetLocationId)) return;
  addDraftAction({
    kind: "move_unit",
    unit_id: unitId,
    target_location_id: targetLocationId,
  });
  setPendingMove(null);
  renderAll();
}

export function cancelMove() {
  if (state.pendingMove) {
    removeMoveForUnit(state.pendingMove.unitId);
  }
  setPendingMove(null);
  renderAll();
}