// static/state.js
export const state = {
  view: null,
  draft: [],
  selection: null,
  pendingMove: null,
};

export function initState(view) {
  state.view = view;
  state.draft = view.draft ? [...view.draft] : [];
  state.selection = null;
  state.pendingMove = null;
}

export function setSelection(sel) {
  state.selection = sel;
}

export function setPendingMove(pm) {
  state.pendingMove = pm;
}

export function addDraftAction(action) {
  state.draft.push(action);
}

export function removeDraftAction(predicate) {
  state.draft = state.draft.filter((a) => !predicate(a));
}

export function removeMoveForUnit(unitId) {
  state.draft = state.draft.filter(
    (a) => !(a.kind === "move_unit" && a.unit_id === unitId)
  );
}