import { buildableOn, costFor, logisticsRadius, hasTag, rules, buildOptions } from "./rules.js";
import { costForAt } from "./validation.js";
import {
  canBuildAt,
  canProduceAt,
  canBattleAgainst,
  enemyOwnersAt,
  powerAgainst,
  activeDraftUnitProductionAt,
  activeDraftBuildingAt,
  activeUnitConstructionSiteAt,
  activeBuildingConstructionSiteAt,
  busyTurnsLeftForUnit,
  busyTurnsLeftForBuilding,
  selectBuildOptions,
  candidateBuildOptions,
  canAffordCost
} from "./validation.js";
import { addDraftAction, removeDraftAction, state } from "./state.js";
import { renderAll } from "./map_render.js";

function positionMenuAtCursor(x, y) {
  const menu = document.getElementById("context-menu");
  if (!menu) return;
  const pad = 8;
  menu.style.position = "fixed";
  menu.style.left = `${x + pad}px`;
  menu.style.top = `${y + pad}px`;
}

function costTitle(typeName, locationId) {
  const c = costForAt(typeName, locationId);
  const parts = [];
  for (const [name, amount] of Object.entries(c)) {
    if (amount) parts.push(`${amount} ${name}`);
  }
  return parts.join(" | ");
}

function addMenuItem(menu, text, opts = {}) {
  const item = document.createElement("div");
  item.className = "menu-item" + (opts.disabled ? " disabled" : "");
  item.textContent = text;
  if (opts.hover || opts.onHover) {
    item.addEventListener("mouseenter", () => {
      if (opts.hover) item.textContent = opts.hover;
      if (opts.onHover) opts.onHover();
    });
    item.addEventListener("mouseleave", () => {
      item.textContent = text;
      if (opts.onLeave) opts.onLeave();
    });
  }
  if (opts.title) item.title = opts.title;
  if (!opts.disabled && opts.onClick) item.onclick = opts.onClick;
  menu.appendChild(item);
  return item;
}

function previewLogistics(locationId) {
  state.previewLogistics = locationId;
  renderAll();
}

function clearPreview() {
  state.previewLogistics = null;
  renderAll();
}

export function openBuildingMenu(locationId, clientX, clientY) {
  const loc = state.view.locations.find((l) => l.id === locationId);
  if (!loc) return;
  const menu = document.getElementById("context-menu");
  menu.innerHTML = "";
  menu.style.display = "block";
  positionMenuAtCursor(clientX, clientY);

  const allBuildingTypes = new Set(Object.keys(rules().buildings || {}));
  for (const t of allBuildingTypes) {
    const isLogistics = hasTag(t, "logistics_center");

    const draftBuild = activeDraftBuildingAt(locationId, t);
    if (draftBuild) {
      const turns = busyTurnsLeftForBuilding(locationId, t);
      addMenuItem(menu, `Cancel build ${t} (${turns} turns)`, {
        hover: refundTitle(t),
        onClick: () => {
          removeDraftAction(
            (a) => a.kind === "build_building" && a.location_id === locationId && a.type_name === t
          );
          closeContextMenu();
          renderAll();
        },
      });
      continue;
    }

    const site = activeBuildingConstructionSiteAt(locationId, t);
    if (site && site.cancellable) {
      addMenuItem(menu, `Cancel build ${t} (${site.turns_left} turns)`, {
        hover: refundTitle(t),
        onClick: () => {
          addDraftAction({ kind: "cancel_construction", construction_site_id: site.id });
          closeContextMenu();
          renderAll();
        },
      });
      continue;
    }

    if ((loc.buildings || []).some((b) => b.is_mine && b.type === t)) continue;
    if (site) continue;

    const options = candidateBuildOptions(t, locationId);
    if (options.length === 0) continue;

    for (const m of options) {
      const cost = costTitleFor(t, m.option);
      const affordable = canAffordCost(m.option.cost || {});
      if (m.reason === null && affordable) {
        addMenuItem(menu, `Build ${t}`, {
          hover: cost,
          onHover: isLogistics ? () => previewLogistics(locationId) : null,
          onLeave: isLogistics ? clearPreview : null,
          onClick: () => {
            addDraftAction({
              kind: "build_building",
              location_id: locationId,
              type_name: t,
              option_index: m.index,
            });
            closeContextMenu();
            renderAll();
          },
        });
      } else {
        const reason = m.reason || "insufficient resources";
        addMenuItem(menu, `Build ${t}`, {
          disabled: true,
          hover: `${cost} — ${reason}`,
          onHover: isLogistics ? () => previewLogistics(locationId) : null,
          onLeave: isLogistics ? clearPreview : null,
        });
      }
    }
  }

  const hasShipyard = loc.buildings.some((b) => b.is_mine && hasTag(b.type, "can_produce"));
  if (hasShipyard) {
    const unitTypes = Object.keys(rules().units || {});
    for (const utype of unitTypes) {
      if (canProduceAt(locationId, utype)) {
        addMenuItem(menu, `Produce ${utype}`, {
          hover: costTitle(utype),
          onClick: () => {
            addDraftAction({ kind: "produce_unit", location_id: locationId, type_name: utype });
            closeContextMenu();
            renderAll();
          },
        });
        continue;
      }
      const draftUnit = activeDraftUnitProductionAt(locationId, utype);
      if (draftUnit) {
        const turns = busyTurnsLeftForUnit(locationId, utype);
        addMenuItem(menu, `Cancel ${utype} (${turns} turns)`, {
          hover: refundTitle(utype),
          onClick: () => {
            removeDraftAction(
              (a) =>
                a.kind === "produce_unit" &&
                a.location_id === locationId &&
                a.type_name === utype
            );
            closeContextMenu();
            renderAll();
          },
        });
        continue;
      }
      const site = activeUnitConstructionSiteAt(locationId, utype);
      if (site && site.cancellable) {
        addMenuItem(menu, `Cancel ${utype} (${site.turns_left} turns)`, {
          hover: refundTitle(utype),
          onClick: () => {
            addDraftAction({ kind: "cancel_construction", construction_site_id: site.id });
            closeContextMenu();
            renderAll();
          },
        });
        continue;
      }
      if (site && !site.cancellable) {
        addMenuItem(menu, `Shipyard busy (${utype}, ${site.turns_left} turns)`, {
          disabled: true,
          hover: `${costTitle(utype)} — shipyard busy, ${site.turns_left} turns left`,
        });
      }
    }
  }

  const isDemolishInDraft = (id) =>
    state.draft.some((a) => a.kind === "demolish" && a.target_id === id);
  for (const b of loc.buildings.filter((b) => b.is_mine)) {
    if (isDemolishInDraft(b.id)) {
      addMenuItem(menu, `Cancel demolish ${b.type}`, {
        hover: refundTitle(b.type),
        onClick: () => {
          removeDraftAction((a) => a.kind === "demolish" && a.target_id === b.id);
          closeContextMenu();
          renderAll();
        },
      });
    } else {
      addMenuItem(menu, `Demolish ${b.type}`, {
        hover: refundTitle(b.type),
        onClick: () => {
          addDraftAction({ kind: "demolish", target_kind: "building", target_id: b.id });
          closeContextMenu();
          renderAll();
        },
      });
    }
  }
  for (const u of loc.units.filter((u) => u.is_mine)) {
    if (isDemolishInDraft(u.id)) {
      addMenuItem(menu, `Cancel demolish ${u.type}`, {
        hover: refundTitle(u.type),
        onClick: () => {
          removeDraftAction((a) => a.kind === "demolish" && a.target_id === u.id);
          closeContextMenu();
          renderAll();
        },
      });
    } else {
      addMenuItem(menu, `Demolish ${u.type}`, {
        hover: refundTitle(u.type),
        onClick: () => {
          addDraftAction({ kind: "demolish", target_kind: "unit", target_id: u.id });
          closeContextMenu();
          renderAll();
        },
      });
    }
  }

  const enemies = enemyOwnersAt(locationId);
  if (enemies.length > 0) {
    const draftBattles = state.draft.filter(
      (a) => a.kind === "battle" && a.location_id === locationId
    );
    if (enemies.length === 1) {
      const { login: target, letter } = enemies[0];
      if (canBattleAgainst(locationId, target)) {
        const { own, enemy } = powerAgainst(locationId, target);
        const already = draftBattles.find((b) => b.target_login === target);
        const battleText = target ? "Провести бой" : "Захватить здания";
        const cancelText = target ? "Отменить бой" : "Отменить захват";
        if (!already) {
          addMenuItem(menu, battleText, {
            hover: `${own} vs ${enemy}`,
            onClick: () => {
              addDraftAction({ kind: "battle", location_id: locationId, target_login: target });
              closeContextMenu();
              renderAll();
            },
          });
        } else {
          addMenuItem(menu, cancelText, {
            hover: `${own} vs ${enemy}`,
            onClick: () => {
              removeDraftAction(
                (a) =>
                  a.kind === "battle" &&
                  a.location_id === locationId &&
                  a.target_login === target
              );
              closeContextMenu();
              renderAll();
            },
          });
        }
      }
    } else {
      const sub = document.createElement("div");
      sub.className = "menu-item submenu";
      sub.textContent = "Провести бой ▸";
      const submenu = document.createElement("div");
      submenu.className = "submenu-items";
      submenu.style.display = "none";
      sub.appendChild(submenu);

      for (const enemyInfo of enemies) {
        const target = enemyInfo.login;
        if (!canBattleAgainst(locationId, target)) continue;
        const { own, enemy } = powerAgainst(locationId, target);
        const already = draftBattles.find((b) => b.target_login === target);
        const item = document.createElement("div");
        item.className = "menu-item";
        const label = already
          ? (target ? `Отменить бой с ${enemyInfo.letter}` : "Отменить захват")
          : (target ? `Бой с ${enemyInfo.letter}` : "Захватить здания");
        item.textContent = label;
        item.addEventListener("mouseenter", () => { item.textContent = `${own} vs ${enemy}`; });
        item.addEventListener("mouseleave", () => { item.textContent = label; });
        item.onclick = (ev) => {
          ev.stopPropagation();
          if (already) {
            removeDraftAction(
              (a) =>
                a.kind === "battle" &&
                a.location_id === locationId &&
                a.target_login === target
            );
          } else {
            addDraftAction({ kind: "battle", location_id: locationId, target_login: target });
          }
          closeContextMenu();
          renderAll();
        };
        submenu.appendChild(item);
      }

      if (submenu.children.length > 0) {
        sub.addEventListener("mouseenter", () => { submenu.style.display = "block"; });
        sub.addEventListener("mouseleave", () => { submenu.style.display = "none"; });
        menu.appendChild(sub);
      }
    }
  }

  if (menu.children.length === 0) menu.style.display = "none";
}

export function openSiteMenu(siteId, clientX, clientY) {
  const menu = document.getElementById("context-menu");
  menu.innerHTML = "";
  menu.style.display = "block";
  positionMenuAtCursor(clientX, clientY);
  const item = document.createElement("div");
  item.className = "menu-item";
  item.textContent = "Cancel construction";
  let siteType = null;
  for (const l of state.view.locations) {
    const s = (l.construction_sites || []).find((c) => c.id === siteId);
    if (s) { siteType = s.type_name; break; }
  }
  if (siteType) {
    item.addEventListener("mouseenter", () => {
      item.textContent = refundTitle(siteType);
    });
    item.addEventListener("mouseleave", () => {
      item.textContent = "Cancel construction";
    });
  }
  item.onclick = () => {
    addDraftAction({ kind: "cancel_construction", construction_site_id: siteId });
    closeContextMenu();
    renderAll();
  };
  menu.appendChild(item);
}

export function closeContextMenu() {
  clearPreview();
  const menu = document.getElementById("context-menu");
  if (menu) menu.style.display = "none";
}
function refundTitle(typeName) {
  const r = rules();
  const st = (r.buildings && r.buildings[typeName]) || (r.units && r.units[typeName]) || {};
  const parts = [];
  for (const [name, amount] of Object.entries(st.demolish_refund || {})) {
    if (amount) parts.push(`${amount} ${name}`);
  }
  return parts.join(" | ") || "0";
}
function costTitleFor(typeName, option) {
  const parts = [];
  for (const [name, amount] of Object.entries(option.cost || {})) {
    if (amount) parts.push(`${amount} ${name}`);
  }
  const conds = [];
  if (option.min_builder_level !== undefined && option.min_builder_level !== null) {
    conds.push(`builder lvl ${option.min_builder_level || 0}`);
  }
  const reqs = option.requires || [];
  if (reqs.includes("logistics_zone")) conds.push("in logistics zone");
  const rep = option.replace || [];
  if (rep.length > 0) conds.push(`replaces ${rep.join(", ")}`);
  const base = parts.join(" | ");
  return conds.length > 0 ? `${base} (${conds.join("; ")})` : base;
}
