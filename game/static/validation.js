import {
  rules,
  costFor,
  buildableOn,
  buildOptions,
  defaultUnitRange,
  unitPower,
  buildingPower,
  hasTag,
  tagsFor,
  expandNames,
} from "./rules.js";
import { state } from "./state.js";

function ownBuildingsAt(locationId) {
  const loc = state.view.locations.find((l) => l.id === locationId);
  if (!loc) return [];
  return loc.buildings.filter((b) => b.is_mine);
}

function ownUnitsAt(locationId) {
  const loc = state.view.locations.find((l) => l.id === locationId);
  if (!loc) return [];
  return loc.units.filter((u) => u.is_mine);
}

function enemyUnitsAt(locationId) {
  const loc = state.view.locations.find((l) => l.id === locationId);
  if (!loc) return [];
  return loc.units.filter((u) => !u.is_mine);
}

function enemyBuildingsAt(locationId) {
  const loc = state.view.locations.find((l) => l.id === locationId);
  if (!loc) return [];
  return loc.buildings.filter((b) => !b.is_mine);
}

function hasOwnBuildingOfType(locationId, typeName) {
  return ownBuildingsAt(locationId).some((b) => b.type === typeName);
}

function hasOwnType(locationId, typeName) {
  return (
    ownBuildingsAt(locationId).some((b) => b.type === typeName) ||
    ownUnitsAt(locationId).some((u) => u.type === typeName)
  );
}

function hasOwnShipyard(locationId) {
  return ownBuildingsAt(locationId).some((b) => hasTag(b.type, "can_produce"));
}

function hasForeignBuilding(locationId) {
  return enemyBuildingsAt(locationId).length > 0;
}

function shipyardBusy(locationId) {
  const loc = state.view.locations.find((l) => l.id === locationId);
  if (!loc) return false;
  return loc.construction_sites.some(
    (c) => c.is_mine && c.target_kind === "unit"
  );
}

function draftHasUnitProductionAt(locationId) {
  return state.draft.some(
    (a) => a.kind === "produce_unit" && a.location_id === locationId
  );
}

function draftHasBuildingAt(locationId, typeName) {
  return state.draft.some(
    (a) =>
      a.kind === "build_building" &&
      a.location_id === locationId &&
      a.type_name === typeName
  );
}

function hasOwnObject(locationId) {
  return ownBuildingsAt(locationId).length > 0 || ownUnitsAt(locationId).length > 0;
}

export function sidePower(locationId) {
  const loc = state.view.locations.find((l) => l.id === locationId);
  if (!loc) return { own: 0, enemy: 0 };
  let own = 0;
  let enemy = 0;
  for (const u of loc.units) {
    const p = unitPower(u.type);
    if (u.is_mine) own += p;
    else enemy += p;
  }
  for (const b of loc.buildings) {
    const p = buildingPower(b.type);
    if (b.is_mine) own += p;
    else enemy += p;
  }
  return { own, enemy };
}

export function enemyOwnersAt(locationId) {
  const loc = state.view.locations.find((l) => l.id === locationId);
  if (!loc) return [];
  const owners = new Map();
  for (const u of loc.units) {
    if (!u.is_mine && u.owner_login) owners.set(u.owner_login, u.owner_letter);
  }
  for (const b of loc.buildings) {
    if (!b.is_mine && b.owner_login) owners.set(b.owner_login, b.owner_letter);
  }
  const result = Array.from(owners.entries()).map(([login, letter]) => ({ login, letter }));
  const neutralBuildings = loc.buildings.filter((b) => !b.is_mine && !b.owner_login);
  if (neutralBuildings.length > 0) {
    result.push({ login: null, letter: "—" });
  }
  return result;
}

export function powerAgainst(locationId, targetLogin) {
  const loc = state.view.locations.find((l) => l.id === locationId);
  if (!loc) return { own: 0, enemy: 0 };
  let own = 0;
  let enemy = 0;
  for (const u of loc.units) {
    const p = unitPower(u.type);
    if (u.is_mine) own += p;
    else if (targetLogin !== null && u.owner_login === targetLogin) enemy += p;
  }
  for (const b of loc.buildings) {
    const p = buildingPower(b.type);
    if (b.is_mine) own += p;
    else if (targetLogin !== null && b.owner_login === targetLogin) enemy += p;
    else if (targetLogin === null && !b.owner_login) enemy += p;
  }
  return { own, enemy };
}

export function canBattleAgainst(locationId, targetLogin) {
  const loc = state.view.locations.find((l) => l.id === locationId);
  if (!loc) return false;
  const ownUnits = loc.units.filter(
    (u) => u.is_mine && hasTag(u.type, "can_fight")
  );
  if (ownUnits.length === 0) return false;

  if (targetLogin === null) {
    const enemyUnits = loc.units.filter((u) => !u.is_mine);
    const enemyBuildings = loc.buildings.filter((b) => !b.is_mine && b.owner_login);
    const neutralBuildings = loc.buildings.filter((b) => !b.is_mine && !b.owner_login);
    if (enemyUnits.length > 0 || enemyBuildings.length > 0) return false;
    if (neutralBuildings.length === 0) return false;
    const { own, enemy } = powerAgainst(locationId, null);
    return own >= enemy;
  }

  const targetUnits = loc.units.filter((u) => u.owner_login === targetLogin);
  const targetBuildings = loc.buildings.filter((b) => b.owner_login === targetLogin);
  if (targetUnits.length === 0 && targetBuildings.length === 0) return false;
  const { own, enemy } = powerAgainst(locationId, targetLogin);
  if (own < enemy) return false;
  if (own === enemy && targetUnits.length === 0) return false;
  return true;
}

export function projection() {
  const p = state.view.player;
  const resources = {};
  for (const [name, rv] of Object.entries(p.resources || {})) {
    resources[name] = {
      current: rv.current,
      income: rv.income,
      spent: 0,
      expected: rv.current + rv.income,
    };
  }
  const apply = (c, sign) => {
    for (const [name, amount] of Object.entries(c)) {
      if (!resources[name]) {
        resources[name] = { current: 0, income: 0, spent: 0, expected: 0 };
      }
      resources[name].spent += sign * amount;
      resources[name].expected -= sign * amount;
    }
  };
  for (const a of state.draft) {
    if (a.kind === "build_building") {
      apply(costForAt(a.type_name, a.location_id, a.option_index ?? null), 1);
    } else if (a.kind === "produce_unit") {
      apply(costFor(a.type_name), 1);
    } else if (a.kind === "cancel_construction") {
      const site = findSite(a.construction_site_id);
      if (site) {
        const r = rules();
        const st = site.target_kind === "building"
          ? ((r.buildings && r.buildings[site.type_name]) || {})
          : ((r.units && r.units[site.type_name]) || {});
        apply(st.demolish_refund || {}, -1);
      }
    }
  }
  return resources;
}

export function canAfford(typeName) {
  const c = costFor(typeName);
  const proj = projection();
  for (const [name, amount] of Object.entries(c)) {
    if ((proj[name]?.expected || 0) < amount) return false;
  }
  return true;
}

export function hasBuilderAt(locationId, minLevel) {
  const loc = state.view.locations.find((l) => l.id === locationId);
  if (!loc) return false;
  for (const u of loc.units) {
    if (!u.is_mine) continue;
    const st = (rules().units && rules().units[u.type]) || {};
    if ((st.builder_level || 0) >= minLevel) return true;
  }
  return false;
}

export function canBuildAt(locationId, typeName) {
  const loc = state.view.locations.find((l) => l.id === locationId);
  if (!loc) return false;
  if (hasOwnBuildingOfType(locationId, typeName)) return false;
  if (draftHasBuildingAt(locationId, typeName)) return false;
  if ((loc.construction_sites || []).some(
    (c) => c.is_mine && c.target_kind === "building" && c.type_name === typeName
  )) return false;
  if (hasForeignBuilding(locationId)) return false;

  const options = selectBuildOptions(typeName, locationId);
  if (options.length === 0) return false;

  const { own, enemy } = sidePower(locationId);
  if (own < enemy) return false;
  for (const m of options) {
    if (canAffordCost(m.option.cost || {})) return true;
  }
  return false;
}

export function canAffordCost(c) {
  const proj = projection();
  for (const [name, amount] of Object.entries(c)) {
    if ((proj[name]?.expected || 0) < amount) return false;
  }
  return true;
}

export function canProduceAt(locationId, typeName) {
  if (!hasOwnShipyard(locationId)) return false;
  if (shipyardBusy(locationId)) return false;
  if (draftHasUnitProductionAt(locationId)) return false;
  if (!canAfford(typeName)) return false;
  return true;
}

export function buildRoute(sourceId, targetId, range) {
  if (sourceId === targetId) return [];
  const byId = new Map(state.view.locations.map((l) => [l.id, l]));
  if (!byId.has(sourceId) || !byId.has(targetId)) return [];
  const r = (range !== undefined && range !== null) ? range : defaultUnitRange();
  const graph = neighborGraph(r);
  const prev = new Map();
  prev.set(sourceId, null);
  const queue = [sourceId];
  let head = 0;
  while (head < queue.length) {
    const cur = queue[head++];
    for (const nxt of graph[cur] || []) {
      if (prev.has(nxt)) continue;
      prev.set(nxt, cur);
      if (nxt === targetId) {
        const route = [];
        let node = targetId;
        while (node !== sourceId && node !== null) {
          route.push(node);
          node = prev.get(node);
        }
        route.reverse();
        return route;
      }
      queue.push(nxt);
    }
  }
  return [];
}

export function canMoveUnit(unitId, targetLocationId) {
  const unitLoc = state.view.locations.find((l) =>
    l.units.some((u) => u.id === unitId && u.is_mine)
  );
  if (!unitLoc) return false;
  const unit = unitLoc.units.find((u) => u.id === unitId);
  if (!unit || !hasTag(unit.type, "movable")) return false;
  if (state.draft.some((a) => a.kind === "move_unit" && a.unit_id === unitId)) return false;
  const target = state.view.locations.find((l) => l.id === targetLocationId);
  if (!target) return false;
  if (unitLoc.id === target.id) return false;
  const st = (rules().units && rules().units[unit.type]) || {};
  const range = st.range !== undefined ? st.range : defaultUnitRange();
  const dx = unitLoc.x - target.x;
  const dy = unitLoc.y - target.y;
  const dist = Math.hypot(dx, dy);
  if (dist <= range) return true;
  const route = buildRoute(unitLoc.id, targetLocationId, range);
  return route.length > 0;
}

export function canCancelSite(siteId) {
  for (const loc of state.view.locations) {
    const site = loc.construction_sites.find((s) => s.id === siteId);
    if (site) return site.cancellable;
  }
  return false;
}

export function activeDraftUnitProductionAt(locationId, typeName) {
  return state.draft.find(
    (a) =>
      a.kind === "produce_unit" &&
      a.location_id === locationId &&
      (typeName === undefined || a.type_name === typeName)
  );
}

export function activeDraftBuildingAt(locationId, typeName) {
  return state.draft.find(
    (a) =>
      a.kind === "build_building" &&
      a.location_id === locationId &&
      a.type_name === typeName
  );
}

export function activeUnitConstructionSiteAt(locationId, typeName) {
  const loc = state.view.locations.find((l) => l.id === locationId);
  if (!loc) return null;
  return (
    loc.construction_sites.find(
      (c) =>
        c.is_mine &&
        c.target_kind === "unit" &&
        (typeName === undefined || c.type_name === typeName)
    ) || null
  );
}

export function activeBuildingConstructionSiteAt(locationId, typeName) {
  const loc = state.view.locations.find((l) => l.id === locationId);
  if (!loc) return null;
  return (
    loc.construction_sites.find(
      (c) =>
        c.is_mine &&
        c.target_kind === "building" &&
        c.type_name === typeName
    ) || null
  );
}

export function busyTurnsLeftForUnit(locationId, typeName) {
  const draft = activeDraftUnitProductionAt(locationId, typeName);
  if (draft) {
    const ut = (rules().units && rules().units[typeName]) || {};
    return ut.build_turns || 0;
  }
  const site = activeUnitConstructionSiteAt(locationId, typeName);
  if (site) return site.turns_left;
  return 0;
}

export function busyTurnsLeftForBuilding(locationId, typeName) {
  const draft = activeDraftBuildingAt(locationId, typeName);
  if (draft) return (rules().buildings && rules().buildings[typeName] && rules().buildings[typeName].build_turns) || 0;
  const site = activeBuildingConstructionSiteAt(locationId, typeName);
  if (site) return site.turns_left;
  return 0;
}

// Эффективная стоимость с учётом замещения (replaces/replace_cost).
// Замещение учитывается по готовым зданиям в локации (не по стройкам).
const LOGISTICS_ZONE_REQ = "logistics_zone";

function optionBaseMatches(locationId, option) {
  const loc = state.view.locations.find((l) => l.id === locationId);
  if (!loc) return false;
  if (!expandNames(option.buildable_on || []).includes(loc.type)) return false;
  for (const req of expandNames(option.requires || [])) {
    if (req === LOGISTICS_ZONE_REQ) {
      if (!loc.logistics_in_zone) return false;
      continue;
    }
    if (!hasOwnType(locationId, req)) return false;
  }
  for (const nw of expandNames(option.not_with || [])) {
    if (hasOwnType(locationId, nw)) return false;
    if (draftHasBuildingAt(locationId, nw)) return false;
  }
  return true;
}

function optionBlockReason(locationId, option) {
  const loc = state.view.locations.find((l) => l.id === locationId);
  if (option.require_own_object !== false && !hasOwnObject(locationId)) {
    return "no own object";
  }
  if (option.min_builder_level !== undefined && option.min_builder_level !== null) {
    const minLevel = option.min_builder_level || 0;
    if (!hasBuilderAt(locationId, minLevel)) {
      return `builder lvl ${minLevel} required`;
    }
  }
  const replace = expandNames(option.replace || []);
  if (replace.length > 0) {
    const hasTarget =
      (loc.buildings || []).some((b) => b.is_mine && replace.includes(b.type)) ||
      (loc.units || []).some((u) => u.is_mine && replace.includes(u.type));
    if (!hasTarget) return "replace target required";
  }
  return null;
}

export function candidateBuildOptions(typeName, locationId) {
  const opts = buildOptions(typeName);
  const base = [];
  for (let i = 0; i < opts.length; i++) {
    if (optionBaseMatches(locationId, opts[i])) {
      base.push({ index: i, option: opts[i] });
    }
  }
  if (base.length === 0) return [];
  const maxPriority = Math.max(...base.map((m) => m.option.priority || 0));
  const top = base.filter((m) => (m.option.priority || 0) === maxPriority);
  const seenCost = new Set();
  const result = [];
  for (const m of top) {
    const key = JSON.stringify(m.option.cost || {});
    if (seenCost.has(key)) continue;
    seenCost.add(key);
    result.push({ ...m, reason: optionBlockReason(locationId, m.option) });
  }
  return result;
}

export function selectBuildOptions(typeName, locationId) {
  return candidateBuildOptions(typeName, locationId)
    .filter((m) => m.reason === null)
    .map(({ index, option }) => ({ index, option }));
}

export function costForAt(typeName, locationId, optionIndex = null) {
  const opts = buildOptions(typeName);
  if (opts.length === 0) {
    const st = (rules().buildings && rules().buildings[typeName]) ||
               (rules().units && rules().units[typeName]) || {};
    return st.cost || {};
  }
  if (optionIndex !== null && optionIndex >= 0 && optionIndex < opts.length) {
    return opts[optionIndex].cost || {};
  }
  const selected = selectBuildOptions(typeName, locationId);
  if (selected.length > 0) return selected[0].option.cost || {};
  return opts[0].cost || {};
}

export function canAffordFor(locationId, typeName, optionIndex = null) {
  const c = costForAt(typeName, locationId, optionIndex);
  return canAffordCost(c);
}
function neighborGraph(range) {
  const r = (range !== undefined && range !== null) ? range : defaultUnitRange();
  if (!state._neighborGraphs) state._neighborGraphs = {};
  if (state._neighborGraphs[r]) return state._neighborGraphs[r];
  const locs = state.view.locations;
  const graph = {};
  for (const l of locs) graph[l.id] = [];
  for (let i = 0; i < locs.length; i++) {
    for (let j = i + 1; j < locs.length; j++) {
      const a = locs[i];
      const b = locs[j];
      if (Math.hypot(a.x - b.x, a.y - b.y) <= r) {
        graph[a.id].push(b.id);
        graph[b.id].push(a.id);
      }
    }
  }
  state._neighborGraphs[r] = graph;
  return graph;
}
function findSite(siteId) {
  for (const loc of state.view.locations) {
    const s = (loc.construction_sites || []).find((c) => c.id === siteId);
    if (s) return s;
  }
  return null;
}
export function leavesOrphanConstruction(unitId) {
  const loc = state.view.locations.find((l) =>
    l.units.some((u) => u.id === unitId && u.is_mine)
  );
  if (!loc) return false;
  const unit = loc.units.find((u) => u.id === unitId);
  if (!unit) return false;
  const ust = (rules().units && rules().units[unit.type]) || {};
  const unitLevel = ust.builder_level || 0;
  if (unitLevel <= 0) return false;
  for (const site of loc.construction_sites || []) {
    if (!site.is_mine || site.target_kind !== "building") continue;
    const bst = (rules().buildings && rules().buildings[site.type_name]) || {};
    const minLevel = bst.min_builder_level || 0;
    if (minLevel <= 0) continue;
    if (unitLevel < minLevel) continue;
    const otherBuilders = loc.units.filter((u) => {
      if (u.id === unitId || !u.is_mine) return false;
      const st = (rules().units && rules().units[u.type]) || {};
      return (st.builder_level || 0) >= minLevel;
    });
    if (otherBuilders.length === 0) return true;
  }
  return false;
}
