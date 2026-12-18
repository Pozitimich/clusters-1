// static/map_render.js
import { state } from "./state.js";
import { scoutRange, logisticsRadius, logisticsConnectRadius } from "./rules.js";
import { buildRoute } from "./validation.js";

const SVG_NS = "http://www.w3.org/2000/svg";
const SCALE = 40;
const px = (v) => v * SCALE;

const UNIT_SLOT = 10;
const BUILDING_SLOT = 10;
const ICON_R = 16;
const LOGI_STROKE = 1;

const LOCATION_STYLE = {
  star: { fill: "#ffe680", symbol: "★" },
  asteroid_field: { fill: "#b0b0b0", symbol: "●" },
  crystal_field: { fill: "#a0e0ff", symbol: "◆" },
};

function routeFor(sourceId, targetId) {
  if (!state.routeCache) state.routeCache = {};
  const key = `${sourceId}->${targetId}`;
  if (state.routeCache[key] !== undefined) return state.routeCache[key];
  const r = buildRoute(sourceId, targetId);
  state.routeCache[key] = r;
  return r;
}

function sortedUnits(loc) {
  return [...loc.units].sort((a, b) => String(a.id).localeCompare(String(b.id)));
}

function unitPosByIndex(loc, i) {
  return {
    x: px(loc.x) + 18 + (i % 3) * UNIT_SLOT,
    y: px(loc.y) + 18 + Math.floor(i / 3) * UNIT_SLOT,
  };
}

function unitPos(loc, unit) {
  const units = sortedUnits(loc);
  const idx = units.findIndex((u) => u.id === unit.id);
  return unitPosByIndex(loc, idx >= 0 ? idx : 0);
}

function drawPolyline(root, points, dashed = true) {
  if (points.length < 2) return;
  const line = document.createElementNS(SVG_NS, "polyline");
  line.setAttribute("points", points.map((p) => `${p.x},${p.y}`).join(" "));
  line.setAttribute("fill", "none");
  line.setAttribute("stroke", "#1e90ff");
  line.setAttribute("stroke-width", "1");
  if (dashed) line.setAttribute("stroke-dasharray", "3 3");
  root.appendChild(line);
}

function logisticsCentersFor(login) {
  const res = [];
  for (const loc of state.view.locations) {
    const hasCenter = loc.buildings.some(
      (b) => b.is_mine && (b.type === "city" || b.type === "logistics_hub")
    );
    if (hasCenter) {
      res.push({
        id: loc.id,
        x: px(loc.x),
        y: px(loc.y),
        connected: !!loc.logistics_connected,
      });
    }
  }
  return res;
}

function componentsOf(centers) {
  const R2 = logisticsConnectRadius() * SCALE;
  const seen = new Set();
  const comps = [];
  for (const c of centers) {
    if (seen.has(c.id)) continue;
    const stack = [c];
    seen.add(c.id);
    const comp = [];
    while (stack.length) {
      const cur = stack.pop();
      comp.push(cur);
      for (const other of centers) {
        if (seen.has(other.id)) continue;
        const d = Math.hypot(cur.x - other.x, cur.y - other.y);
        if (d <= R2) {
          seen.add(other.id);
          stack.push(other);
        }
      }
    }
    comps.push(comp);
  }
  return comps;
}

function previewConnectsToGate(locationId) {
  const loc = state.view.locations.find((l) => l.id === locationId);
  if (!loc) return false;
  const R2 = logisticsConnectRadius();
  for (const other of state.view.locations) {
    const hasGate = other.buildings.some((b) => b.is_mine && b.type === "gate");
    const hasConnectedCenter =
      other.logistics_connected &&
      other.buildings.some((b) => b.is_mine && (b.type === "city" || b.type === "logistics_hub"));
    if (!hasGate && !hasConnectedCenter) continue;
    const d = Math.hypot(loc.x - other.x, loc.y - other.y);
    if (d <= R2) return true;
  }
  return false;
}

function drawLogisticsContours(root) {
  const showAll = state.showLogistics;
  const previewId = state.previewLogistics;
  const radius = logisticsRadius() * SCALE;
  const connectRadius = logisticsConnectRadius() * SCALE;

  if (showAll) {
    const centers = logisticsCentersFor();
    const comps = componentsOf(centers);

    // основные окружности по компонентам
    let maskIndex = 0;
    for (const comp of comps) {
      const defs = document.createElementNS(SVG_NS, "defs");
      const mask = document.createElementNS(SVG_NS, "mask");
      const maskId = `logi-mask-${maskIndex++}`;
      mask.setAttribute("id", maskId);
      const bg = document.createElementNS(SVG_NS, "rect");
      bg.setAttribute("x", "-100000");
      bg.setAttribute("y", "-100000");
      bg.setAttribute("width", "200000");
      bg.setAttribute("height", "200000");
      bg.setAttribute("fill", "white");
      mask.appendChild(bg);
      for (const c of comp) {
        const inner = document.createElementNS(SVG_NS, "circle");
        inner.setAttribute("cx", c.x);
        inner.setAttribute("cy", c.y);
        inner.setAttribute("r", String(Math.max(0, radius - LOGI_STROKE)));
        inner.setAttribute("fill", "black");
        mask.appendChild(inner);
      }
      defs.appendChild(mask);
      root.appendChild(defs);

      for (const c of comp) {
        const circle = document.createElementNS(SVG_NS, "circle");
        circle.setAttribute("cx", c.x);
        circle.setAttribute("cy", c.y);
        circle.setAttribute("r", String(radius));
        circle.setAttribute("fill", "none");
        circle.setAttribute("stroke", c.connected ? "#2e8b57" : "#999999");
        circle.setAttribute("stroke-width", "1");
        circle.setAttribute("mask", `url(#${maskId})`);
        root.appendChild(circle);
      }
    }

    // зона 2R (поверх)
    {
      const defs2 = document.createElementNS(SVG_NS, "defs");
      const mask2 = document.createElementNS(SVG_NS, "mask");
      mask2.setAttribute("id", "logi-connect-mask");
      const bg2 = document.createElementNS(SVG_NS, "rect");
      bg2.setAttribute("x", "-100000");
      bg2.setAttribute("y", "-100000");
      bg2.setAttribute("width", "200000");
      bg2.setAttribute("height", "200000");
      bg2.setAttribute("fill", "white");
      mask2.appendChild(bg2);
      for (const c of centers) {
        const inner = document.createElementNS(SVG_NS, "circle");
        inner.setAttribute("cx", c.x);
        inner.setAttribute("cy", c.y);
        inner.setAttribute("r", String(Math.max(0, connectRadius - LOGI_STROKE)));
        inner.setAttribute("fill", "black");
        mask2.appendChild(inner);
      }
      defs2.appendChild(mask2);
      root.appendChild(defs2);

      for (const c of centers) {
        const circle = document.createElementNS(SVG_NS, "circle");
        circle.setAttribute("cx", c.x);
        circle.setAttribute("cy", c.y);
        circle.setAttribute("r", String(connectRadius));
        circle.setAttribute("fill", "none");
        circle.setAttribute("stroke", "#7a7aff");
        circle.setAttribute("stroke-width", "1.5");
        circle.setAttribute("stroke-dasharray", "6 4");
        circle.setAttribute("mask", "url(#logi-connect-mask)");
        root.appendChild(circle);
      }
    }
  }

  if (previewId) {
    const loc = state.view.locations.find((l) => l.id === previewId);
    if (loc) {
      const connects = previewConnectsToGate(previewId);
      const c = document.createElementNS(SVG_NS, "circle");
      c.setAttribute("cx", px(loc.x));
      c.setAttribute("cy", px(loc.y));
      c.setAttribute("r", String(radius));
      c.setAttribute("fill", "none");
      c.setAttribute("stroke", connects ? "#2e8b57" : "#999999");
      c.setAttribute("stroke-width", "1.5");
      c.setAttribute("stroke-dasharray", "6 4");
      root.appendChild(c);
    }
  }
}

function clearAndRender() {
  const svg = document.querySelector("svg.map");
  if (!svg) return;
  while (svg.firstChild) svg.removeChild(svg.firstChild);

  const root = document.createElementNS(SVG_NS, "g");
  root.setAttribute("class", "map-root");
  svg.appendChild(root);

  drawLogisticsContours(root);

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

    const units = sortedUnits(loc);
    units.forEach((u, i) => {
      const pos = unitPosByIndex(loc, i);
      const c = document.createElementNS(SVG_NS, "circle");
      c.setAttribute("data-unit-id", u.id);
      c.setAttribute("cx", pos.x);
      c.setAttribute("cy", pos.y);
      c.setAttribute("r", "4");
      c.setAttribute("fill", u.is_mine ? "#1e90ff" : "#87cefa");
      g.appendChild(c);
      if (!u.is_mine) {
        const t = document.createElementNS(SVG_NS, "text");
        t.setAttribute("x", pos.x);
        t.setAttribute("y", pos.y - 6);
        t.setAttribute("font-size", "8");
        t.setAttribute("fill", u.owner_color);
        t.textContent = u.owner_letter;
        g.appendChild(t);
      }
    });

    loc.construction_sites.forEach((c, i) => {
      if (c.target_kind === "unit") {
        const pos = unitPosByIndex(loc, units.length + i);
        const circ = document.createElementNS(SVG_NS, "circle");
        circ.setAttribute("data-site-id", c.id);
        circ.setAttribute("cx", pos.x);
        circ.setAttribute("cy", pos.y);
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
    draftUnits.forEach((a, i) => {
      const pos = unitPosByIndex(loc, units.length + i);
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

    root.appendChild(g);
  }

  // Маршруты юнитов (из view)
  for (const loc of state.view.locations) {
    const units = sortedUnits(loc);
    for (const u of units) {
      if (!u.route || u.route.length === 0) continue;
      const from = unitPos(loc, u);
      const pts = [{ x: from.x, y: from.y }];
      for (const rid of u.route) {
        const rl = state.view.locations.find((l) => l.id === rid);
        if (rl) pts.push({ x: px(rl.x), y: px(rl.y) });
      }
      drawPolyline(root, pts);
    }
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
      root.appendChild(c);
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
    const route = routeFor(src.id, dst.id);
    if (route.length > 0) {
      const pts = [{ x: from.x, y: from.y }];
      for (const rid of route) {
        const rl = state.view.locations.find((l) => l.id === rid);
        if (rl) pts.push({ x: px(rl.x), y: px(rl.y) });
      }
      drawPolyline(root, pts);
    } else {
      const line = document.createElementNS(SVG_NS, "line");
      line.setAttribute("x1", from.x);
      line.setAttribute("y1", from.y);
      line.setAttribute("x2", px(dst.x));
      line.setAttribute("y2", px(dst.y));
      line.setAttribute("stroke", "#1e90ff");
      line.setAttribute("stroke-width", "1");
      root.appendChild(line);
    }
  }

  if (
    state.pendingMove &&
    state.hoverMoveTarget &&
    state.hoverMoveTarget !== state.pendingMove.sourceLocationId
  ) {
    const src = state.view.locations.find(
      (l) => l.id === state.pendingMove.sourceLocationId
    );
    const dst = state.view.locations.find((l) => l.id === state.hoverMoveTarget);
    if (src && dst) {
      const unit = src.units.find((u) => u.id === state.pendingMove.unitId);
      const from = unit ? unitPos(src, unit) : { x: px(src.x), y: px(src.y) };
      const route = routeFor(src.id, dst.id);
      if (route.length > 0) {
        const pts = [{ x: from.x, y: from.y }];
        for (const rid of route) {
          const rl = state.view.locations.find((l) => l.id === rid);
          if (rl) pts.push({ x: px(rl.x), y: px(rl.y) });
        }
        drawPolyline(root, pts);
      } else {
        const d = Math.hypot(src.x - dst.x, src.y - dst.y);
        if (d <= scoutRange()) {
          const line = document.createElementNS(SVG_NS, "line");
          line.setAttribute("class", "hover-move-path");
          line.setAttribute("x1", from.x);
          line.setAttribute("y1", from.y);
          line.setAttribute("x2", px(dst.x));
          line.setAttribute("y2", px(dst.y));
          line.setAttribute("stroke", "#1e90ff");
          line.setAttribute("stroke-width", "1");
          line.setAttribute("stroke-dasharray", "3 3");
          root.appendChild(line);
        }
      }
    }
  }
}

export function renderAll() {
  state.routeCache = {};
  clearAndRender();
  window.dispatchEvent(new CustomEvent("draft-updated"));
}