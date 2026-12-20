// static/state.js
export const state = {
  view: null,
  draft: [],
  viewingTurn: null,
  isHistory: false,
  availableTurns: [],
  selection: null,
  pendingMove: null,
  hoverMoveTarget: null,
  previewLogistics: null,
  logisticsMode: "off", // "off" | "r1" | "r2"
  mapView: { scale: 1.0, offsetX: 0, offsetY: 0 },
  routeCache: {},
  _neighborGraphs: {},
  _mapVersion: null,
};

export function initState(view) {
  const mapChanged = state._mapVersion !== view.map_version;
  state.view = view;
  state.isHistory = !!view.is_history;
  state.viewingTurn = view.viewing_turn ?? null;
  state.draft = view.draft ? [...view.draft] : [];
  state.selection = null;
  state.pendingMove = null;
  state.hoverMoveTarget = null;
  state.previewLogistics = null;
  state.routeCache = {};
  if (mapChanged) {
    state._neighborGraphs = {};
    state._mapVersion = view.map_version;
  }
}

export function setSelection(sel) { state.selection = sel; }
export function setPendingMove(pm) { state.pendingMove = pm; }
export function setHoverMoveTarget(locId) { state.hoverMoveTarget = locId; }
export function setPreviewLogistics(locId) { state.previewLogistics = locId; }
export function setLogisticsMode(mode) { state.logisticsMode = mode; }
export function addDraftAction(action) { state.draft.push(action); }
export function removeDraftAction(predicate) { state.draft = state.draft.filter((a) => !predicate(a)); }
export function removeMoveForUnit(unitId) {
  state.draft = state.draft.filter((a) => !(a.kind === "move_unit" && a.unit_id === unitId));
}