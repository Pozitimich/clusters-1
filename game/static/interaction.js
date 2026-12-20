// static/interaction.js
import { setSelection, state, removeDraftAction, setHoverMoveTarget } from "./state.js";
import { openBuildingMenu, openSiteMenu, closeContextMenu } from "./building_menu.js";
import { startMove, tryMoveTo, cancelMove } from "./movement.js";
import { renderAll } from "./map_render.js";

export function bindInteractions() {
  document.addEventListener("click", (ev) => {
    if (state.isHistory) return;
    const target = ev.target;
    if (target.closest("#context-menu")) return;

    const cancelDemolishEl = target.closest("[data-cancel-demolish]");
    if (cancelDemolishEl) {
      const id = cancelDemolishEl.getAttribute("data-cancel-demolish");
      removeDraftAction((a) => a.kind === "demolish" && a.target_id === id);
      renderAll();
      return;
    }

    const battleEl = target.closest("[data-battle-location-id]");
    if (battleEl) {
      const locId = battleEl.getAttribute("data-battle-location-id");
      const targetLogin = battleEl.getAttribute("data-battle-target");
      removeDraftAction(
        (a) =>
          a.kind === "battle" &&
          a.location_id === locId &&
          (a.target_login || "") === (targetLogin || "")
      );
      renderAll();
      return;
    }

    const locEl = target.closest("[data-location-id]");
    const unitEl = target.closest("[data-unit-id]");
    const siteEl = target.closest("[data-site-id]");
    const buildingEl = target.closest("[data-building-id]");

    if (state.pendingMove) {
      if (unitEl) {
        const otherId = unitEl.getAttribute("data-unit-id");
        if (otherId !== state.pendingMove.unitId) {
          startMove(otherId);
          return;
        }
        cancelMove();
        return;
      }
      if (locEl) {
        tryMoveTo(locEl.getAttribute("data-location-id"));
        return;
      }
      cancelMove();
      return;
    }

    if (siteEl) {
      openSiteMenu(siteEl.getAttribute("data-site-id"), ev.clientX, ev.clientY);
      return;
    }
    if (unitEl) {
      startMove(unitEl.getAttribute("data-unit-id"));
      return;
    }
    if (buildingEl) {
      setSelection({ kind: "building", id: buildingEl.getAttribute("data-building-id") });
      renderAll();
      return;
    }
    if (locEl) {
      const locId = locEl.getAttribute("data-location-id");
      setSelection({ kind: "location", id: locId });
      openBuildingMenu(locId, ev.clientX, ev.clientY);
      return;
    }
    closeContextMenu();
  });

  document.addEventListener("mousemove", (ev) => {
    if (!state.pendingMove) return;
    const locEl = ev.target.closest?.("[data-location-id]");
    const locId = locEl ? locEl.getAttribute("data-location-id") : null;
    if (locId !== state.hoverMoveTarget) {
      setHoverMoveTarget(locId);
      renderAll();
    }
  });
}
