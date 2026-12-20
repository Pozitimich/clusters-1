import { state } from "./state.js";

export function rules() {
  return state.view.rules;
}

function typeStats(typeName) {
  const r = rules();
  if (r.buildings && r.buildings[typeName]) return r.buildings[typeName];
  if (r.units && r.units[typeName]) return r.units[typeName];
  return {};
}

export function costFor(typeName) {
  return typeStats(typeName).cost || {};
}

export function buildTurnsFor(typeName) {
  return typeStats(typeName).build_turns || 0;
}

export function expandNames(names) {
  const groups = rules().tag_groups || {};
  const out = [];
  for (const n of names || []) {
    if (groups[n]) out.push(...groups[n]);
    else out.push(n);
  }
  return out;
}

export function buildOptions(typeName) {
  const r = rules();
  const st = (r.buildings && r.buildings[typeName]) || {};
  return st.build_options || [];
}

export function buildableOn(locationType) {
  const r = rules();
  const out = [];
  for (const [name, st] of Object.entries(r.buildings || {})) {
    const opts = st.build_options || [];
    if (opts.some((o) => expandNames(o.buildable_on || []).includes(locationType))) {
      out.push(name);
    }
  }
  return out;
}

export function defaultUnitRange() {
  const r = rules();
  const units = r.units || {};
  for (const [name, st] of Object.entries(units)) {
    if ((st.tags || []).includes("movable") && st.range !== undefined) {
      return st.range;
    }
  }
  return 0;
}

export function colorForLetter(letter) {
  const r = rules();
  const idx = r.player_letters.indexOf(letter);
  if (idx < 0) return "#808080";
  return r.player_colors[idx % r.player_colors.length];
}

export function unitPower(typeName) {
  const r = rules();
  return (r.units && r.units[typeName] && r.units[typeName].power) || 0;
}

export function buildingPower(typeName) {
  const r = rules();
  return (r.buildings && r.buildings[typeName] && r.buildings[typeName].power) || 0;
}

export function logisticsRadius() {
  return rules().logistics_radius || 6.0;
}

export function logisticsConnectRadius() {
  return rules().logistics_connect_radius || (logisticsRadius() * 2);
}

export function tagsFor(typeName) {
  return typeStats(typeName).tags || [];
}

export function hasTag(typeName, tag) {
  return tagsFor(typeName).includes(tag);
}

export function locationRender(locationType) {
  const r = rules();
  const loc = r.locations && r.locations[locationType];
  return (loc && loc.render) || { fill: "#cccccc", symbol: "?" };
}

export function resourceRender(name) {
  const r = rules();
  const res = r.resources && r.resources[name];
  return (res && res.render) || { name, color: "#888", symbol: "?" };
}

export function unitRender(typeName) {
  const r = rules();
  const u = r.units && r.units[typeName];
  return (u && u.render) || { shape: "circle", color: "#1e90ff" };
}

export function buildingRender(typeName) {
  const r = rules();
  const b = r.buildings && r.buildings[typeName];
  return (b && b.render) || { shape: "square", color: "#2e8b57" };
}
export function findMoveById(id) {
  return (state.view.moves || []).find((m) => m.unit_id === id);
}
