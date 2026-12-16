// static/map_render.js
import { state } from "./state.js";
import { scoutRange } from "./rules.js";

const SVG_NS = "http://www.w3.org/2000/svg";
const SCALE = 40;
const px = (v) => v * SCALE;

const UNIT_SLOT = 10;
const BUILDING_SLOT = 10;
const ICON_R = 16;

const LOCATION_STYLE = {
  star: { fill: "#ffe680", symbol: "★" },
  asteroid_field: { fill: "#b0b0b0", symbol: "●" },
  crystal_field: { fill: "#a0e0ff", symbol: "◆" },
};

function unitPos(loc, unit) {
  const idx = loc.units.findIndex((u) => u.id === unit.id);
  const i = idx >= 0 ? idx : 0;
  return {
    x: px(loc.x) + 18 + (i % 3) * UNIT_SLOT,
    y: px(loc.y) + 18 + Math.floor(i / 3) * UNIT_SLOT,
  };
}

function draftUnitPos(loc, draftIndex, existingUnitsCount) {
  const i = existingUnitsCount + draftIndex;
  return {
    x: px(loc.x) + 18 + (i % 3) * UNIT_SLOT,
    y: px(loc.y) + 18 + Math.floor(i / 3) * UNIT_SLOT,
  };
}

function clearAndRender() {
  const svg = document.querySelector("svg.map");
  if (!svg) return;
  while (svg.firstChild) svg.removeChild(svg.firstChild);

  for (const loc of state.view.locations) {
    const cx = px(loc.x);
    const cy = px(loc.y);
    const style = LOCATION_STYLE[loc.type] || { fill: "#cccccc", symbol: "?" };
    const stroke = loc.owner_color || "#888";

    const g = document.createElementNS(SVG_NS, "g");
    g.setAttribute("class", "location");
    g.setAttribute("data-location-id", loc.id);

    const circle = document.createElementNS(SVG_NS, "circle");
    circle.setAttribute("cx", cx);
    circle.setAttribute("cy", cy);
    circle.setAttribute("r", String(ICON_R));
    circle.setAttribute("fill", style.fill);
    circle.setAttribute("fill-opacity", "0.35");
    circle.setAttribute("stroke", stroke);
    circle.setAttribute("stroke-width", "2");
    g.appendChild(circle);

    const symbol = document.createElementNS(SVG_NS, "text");
    symbol.setAttribute("x", cx);
    symbol.setAttribute("y", cy + 4);
    symbol.setAttribute("text-anchor", "middle");
    symbol.setAttribute("font-size", "12");
    symbol.textContent = style.symbol;
    g.appendChild(symbol);

    if (loc.owner_letter) {
      const ol = document.createElementNS(SVG_NS, "text");
      ol.setAttribute("x", cx);
      ol.setAttribute("y", cy - ICON_R - 4);
      ol.setAttribute("text-anchor", "middle");
      ol.setAttribute("font-size", "12");
      ol.setAttribute("fill", loc.owner_color);
      ol.textContent = loc.owner_letter;
      g.appendChild(ol);
    }

    loc.buildings.forEach((b, i) => {
      const bx = cx - 18 + (i % 3) * BUILDING_SLOT;
      const by = cy - 18 - Math.floor(i / 3) * BUILDING_SLOT;
      const rect = document.createElementNS(SVG_NS, "rect");
      rect.setAttribute("data-building-id", b.id);
      rect.setAttribute("x", bx);
      rect.setAttribute("y", by);
      rect.setAttribute("width", "7");
      rect.setAttribute("height", "7");
      rect.setAttribute("fill", b.is_mine ? "#2e8b57" : "#8fbc8f");
      g.appendChild(rect);
      if (!b.is_mine) {
        const t = document.createElementNS(SVG_NS, "text");
        t.setAttribute("x", bx);
        t.setAttribute("y", by - 2);
        t.setAttribute("font-size", "8");
        t.setAttribute("fill", b.owner_color);
        t.textContent = b.owner_letter;
        g.appendChild(t);
      }
    });

    loc.units.forEach((u, i) => {
      const ux = cx + 18 + (i % 3) * UNIT_SLOT;
      const uy = cy + 18 + Math.floor(i / 3) * UNIT_SLOT;
      const c = document.createElementNS(SVG_NS, "circle");
      c.setAttribute("data-unit-id", u.id);
      c.setAttribute("cx", ux);
      c.setAttribute("cy", uy);
      c.setAttribute("r", "4");
      c.setAttribute("fill", u.is_mine ? "#1e90ff" : "#87cefa");
      g.appendChild(c);
      if (!u.is_mine) {
        const t = document.createElementNS(SVG_NS, "text");
        t.setAttribute("x", ux);
        t.setAttribute("y", uy - 6);
        t.setAttribute("font-size", "8");
        t.setAttribute("fill", u.owner_color);
        t.textContent = u.owner_letter;
        g.appendChild(t);
      }
    });

    loc.construction_sites.forEach((c, i) => {
      if (c.target_kind === "unit") {
        const ux = cx + 18 + (i % 3) * UNIT_SLOT;
        const uy = cy + 18 + Math.floor(i / 3) * UNIT_SLOT;
        const circ = document.createElementNS(SVG_NS, "circle");
        circ.setAttribute("data-site-id", c.id);
        circ.setAttribute("cx", ux);
        circ.setAttribute("cy", uy);
        circ.setAttribute("r", "4");
        circ.setAttribute("fill", "none");
        circ.setAttribute("stroke", "#1e90ff");
        circ.setAttribute("stroke-width", "1.5");
        circ.setAttribute("stroke-dasharray", "2 2");
        g.appendChild(circ);
      } else {
        const sx = cx - 18 + (i % 3) * BUILDING_SLOT;
        const sy = cy + 18 + Math.floor(i / 3) * BUILDING_SLOT;
        const rect = document.createElementNS(SVG_NS, "rect");
        rect.setAttribute("data-site-id", c.id);
        rect.setAttribute("x", sx);
        rect.setAttribute("y", sy);
        rect.setAttribute("width", "7");
        rect.setAttribute("height", "7");
        rect.setAttribute("fill", "#ffd700");
        g.appendChild(rect);
      }
    });

    const draftBuildings = state.draft.filter(
      (a) => a.kind === "build_building" && a.location_id === loc.id
    );
    draftBuildings.forEach((a, i) => {
      const bx = cx - 18 + (i % 3) * BUILDING_SLOT;
      const by = cy - 18 - Math.floor(i / 3) * BUILDING_SLOT;
      const rect = document.createElementNS(SVG_NS, "rect");
      rect.setAttribute("x", bx);
      rect.setAttribute("y", by);
      rect.setAttribute("width", "7");
      rect.setAttribute("height", "7");
      rect.setAttribute("fill", "#ffe680");
      rect.setAttribute("stroke", "#b8860b");
      rect.setAttribute("stroke-dasharray", "2 2");
      g.appendChild(rect);
    });

    const draftUnits = state.draft.filter(
      (a) => a.kind === "produce_unit" && a.location_id === loc.id
    );
    const existingUnitsCount = loc.units.length;
    draftUnits.forEach((a, i) => {
      const pos = draftUnitPos(loc, i, existingUnitsCount);
      const c = document.createElementNS(SVG_NS, "circle");
      c.setAttribute("cx", pos.x);
      c.setAttribute("cy", pos.y);
      c.setAttribute("r", "4");
      c.setAttribute("fill", "none");
      c.setAttribute("stroke", "#1e90ff");
      c.setAttribute("stroke-width", "1.5");
      c.setAttribute("stroke-dasharray", "2 2");
      g.appendChild(c);
    });

    // Иконка боя из черновика
        // Иконки боёв из черновика (по одной на target_login)
    const draftBattles = state.draft.filter(
      (a) => a.kind === "battle" && a.location_id === loc.id
    );
    draftBattles.forEach((battle, i) => {
      const bx = cx + (i - (draftBattles.length - 1) / 2) * 18;
      const by = cy - ICON_R - 18;
      const c = document.createElementNS(SVG_NS, "circle");
      c.setAttribute("data-battle-location-id", loc.id);
      c.setAttribute("data-battle-target", battle.target_login || "");
      c.setAttribute("cx", bx);
      c.setAttribute("cy", by);
      c.setAttribute("r", "8");
      c.setAttribute("fill", "#ff4444");
      c.setAttribute("fill-opacity", "0.8");
      c.setAttribute("stroke", "#660000");
      c.setAttribute("stroke-width", "1");
      g.appendChild(c);
      const t = document.createElementNS(SVG_NS, "text");
      t.setAttribute("x", bx);
      t.setAttribute("y", by + 4);
      t.setAttribute("text-anchor", "middle");
      t.setAttribute("font-size", "10");
      t.setAttribute("fill", "#fff");
      t.textContent = "⚔";
      g.appendChild(t);
    });

    svg.appendChild(g);
  }

  if (state.pendingMove) {
    const src = state.view.locations.find(
      (l) => l.id === state.pendingMove.sourceLocationId
    );
    if (src) {
      const c = document.createElementNS(SVG_NS, "circle");
      c.setAttribute("class", "move-radius");
      c.setAttribute("cx", px(src.x));
      c.setAttribute("cy", px(src.y));
      c.setAttribute("r", String(scoutRange() * SCALE));
      c.setAttribute("fill", "none");
      c.setAttribute("stroke", "#1e90ff");
      c.setAttribute("stroke-width", "1");
      c.setAttribute("stroke-dasharray", "4 4");
      svg.appendChild(c);
    }
  }

  for (const a of state.draft) {
    if (a.kind !== "move_unit") continue;
    const src = state.view.locations.find((l) =>
      l.units.some((u) => u.id === a.unit_id)
    );
    const dst = state.view.locations.find((l) => l.id === a.target_location_id);
    if (!src || !dst) continue;
    const unit = src.units.find((u) => u.id === a.unit_id);
    const from = unit ? unitPos(src, unit) : { x: px(src.x), y: px(src.y) };
    const line = document.createElementNS(SVG_NS, "line");
    line.setAttribute("x1", from.x);
    line.setAttribute("y1", from.y);
    line.setAttribute("x2", px(dst.x));
    line.setAttribute("y2", px(dst.y));
    line.setAttribute("stroke", "#1e90ff");
    line.setAttribute("stroke-width", "1");
    svg.appendChild(line);
  }
}

export function renderAll() {
  clearAndRender();
  window.dispatchEvent(new CustomEvent("draft-updated"));
}
