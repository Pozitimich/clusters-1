// static/validation.js
import { rules, costFor, buildableOn, scoutRange, unitPower, buildingPower } from "./rules.js";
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

function hasOwnShipyard(locationId) {
  return ownBuildingsAt(locationId).some((b) => b.type === "shipyard");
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
  const neutralBuildings = loc.buildings.filter(
    (b) => !b.is_mine && !b.owner_login
  );
  const result = Array.from(owners.entries()).map(([login, letter]) => ({ login, letter }));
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
  }
  return { own, enemy };
}

export function canBattleAgainst(locationId, targetLogin) {
  const loc = state.view.locations.find((l) => l.id === locationId);
  if (!loc) return false;
  const ownUnits = loc.units.filter((u) => u.is_mine);
  if (ownUnits.length === 0) return false;

  if (targetLogin === null) {
    // нейтральные здания: нет чужих юнитов и нет чужих зданий с владельцем
    const enemyUnits = loc.units.filter((u) => !u.is_mine);
    const enemyBuildings = loc.buildings.filter(
      (b) => !b.is_mine && b.owner_login
    );
    const neutralBuildings = loc.buildings.filter(
      (b) => !b.is_mine && !b.owner_login
    );
    if (enemyUnits.length > 0 || enemyBuildings.length > 0) return false;
    return neutralBuildings.length > 0;
  }

  const targetUnits = loc.units.filter((u) => u.owner_login === targetLogin);
  const targetBuildings = loc.buildings.filter(
    (b) => b.owner_login === targetLogin
  );
  if (targetUnits.length === 0 && targetBuildings.length === 0) return false;
  const { own, enemy } = powerAgainst(locationId, targetLogin);
  if (own < enemy) return false;
  if (own === enemy && targetUnits.length === 0) return false;
  return true;
}

export function projection() {
  const p = state.view.player;
  const incomeMetal = p.metal.income;
  const incomeCrystals = p.crystals.income;
  let spentMetal = 0;
  let spentCrystals = 0;
  for (const a of state.draft) {
    if (a.kind === "build_building" || a.kind === "produce_unit") {
      const c = costFor(a.type_name);
      spentMetal += c.metal;
      spentCrystals += c.crystals;
    }
  }
  return {
    metal: {
      current: p.metal.current,
      income: incomeMetal,
      spent: spentMetal,
      expected: p.metal.current + incomeMetal - spentMetal,
    },
    crystals: {
      current: p.crystals.current,
      income: incomeCrystals,
      spent: spentCrystals,
      expected: p.crystals.current + incomeCrystals - spentCrystals,
    },
  };
}

export function canAfford(typeName) {
  const c = costFor(typeName);
  const proj = projection();
  return (
    proj.metal.expected - c.metal >= 0 &&
    proj.crystals.expected - c.crystals >= 0
  );
}

export function canBuildAt(locationId, typeName) {
  const loc = state.view.locations.find((l) => l.id === locationId);
  if (!loc) return false;
  if (!buildableOn(loc.type).includes(typeName)) return false;
  if (hasOwnBuildingOfType(locationId, typeName)) return false;
  if (draftHasBuildingAt(locationId, typeName)) return false;
  if (hasForeignBuilding(locationId)) return false;
  if (!hasOwnObject(locationId)) return false;
  const { own, enemy } = sidePower(locationId);
  if (own < enemy) return false;
  if (!canAfford(typeName)) return false;
  return true;
}

export function canProduceAt(locationId, typeName) {
  if (!hasOwnShipyard(locationId)) return false;
  if (shipyardBusy(locationId)) return false;
  if (draftHasUnitProductionAt(locationId)) return false;
  if (!canAfford(typeName)) return false;
  return true;
}

export function canMoveUnit(unitId, targetLocationId) {
  const unitLoc = state.view.locations.find((l) =>
    l.units.some((u) => u.id === unitId && u.is_mine)
  );
  if (!unitLoc) return false;
  const target = state.view.locations.find((l) => l.id === targetLocationId);
  if (!target) return false;
  if (unitLoc.id === target.id) return false;
  const dx = unitLoc.x - target.x;
  const dy = unitLoc.y - target.y;
  const dist = Math.hypot(dx, dy);
  return dist <= scoutRange();
}

export function canCancelSite(siteId) {
  for (const loc of state.view.locations) {
    const site = loc.construction_sites.find((s) => s.id === siteId);
    if (site) return site.cancellable;
  }
  return false;
}

export function activeDraftUnitProductionAt(locationId) {
  return state.draft.find(
    (a) => a.kind === "produce_unit" && a.location_id === locationId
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

export function activeUnitConstructionSiteAt(locationId) {
  const loc = state.view.locations.find((l) => l.id === locationId);
  if (!loc) return null;
  return (
    loc.construction_sites.find(
      (c) => c.is_mine && c.target_kind === "unit"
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

export function busyTurnsLeftForUnit(locationId) {
  const draft = activeDraftUnitProductionAt(locationId);
  if (draft) return rules().build_turns["scout"] || 0;
  const site = activeUnitConstructionSiteAt(locationId);
  if (site) return site.turns_left;
  return 0;
}

export function busyTurnsLeftForBuilding(locationId, typeName) {
  const draft = activeDraftBuildingAt(locationId, typeName);
  if (draft) return rules().build_turns[typeName] || 0;
  const site = activeBuildingConstructionSiteAt(locationId, typeName);
  if (site) return site.turns_left;
  return 0;
}
