// static/rules.js
import { state } from "./state.js";

export function rules() {
  return state.view.rules;
}

export function costFor(typeName) {
  const r = rules();
  return {
    metal: r.cost_metal[typeName] || 0,
    crystals: r.cost_crystals[typeName] || 0,
  };
}

export function buildTurnsFor(typeName) {
  return rules().build_turns[typeName] || 0;
}

export function buildableOn(locationType) {
  return rules().buildable_buildings[locationType] || [];
}

export function scoutRange() {
  return rules().scout_range;
}

export function extractorIncome(locationType) {
  return rules().extractor_income[locationType] || {};
}

export function colorForLetter(letter) {
  const r = rules();
  const idx = r.player_letters.indexOf(letter);
  if (idx < 0) return "#808080";
  return r.player_colors[idx % r.player_colors.length];
}

export function unitPower(typeName) {
  return rules().unit_power[typeName] || 0;
}

export function buildingPower(typeName) {
  return rules().building_power[typeName] || 0;
}

export function logisticsRadius() {
  return rules().logistics_radius || 6.0;
}

export function logisticsConnectRadius() {
  return rules().logistics_connect_radius || (logisticsRadius() * 2);
}

export function cityIncome() {
  return rules().city_income || { metal: 1 };
}
