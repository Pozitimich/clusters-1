// static/map_render.js
import { state } from "./state.js";
import { rules, defaultUnitRange, logisticsRadius, logisticsConnectRadius, locationRender, hasTag, unitRender, buildingRender } from "./rules.js";
import { buildRoute } from "./validation.js";

const SVG_NS = "http://www.w3.org/2000/svg";
export const SCALE = 40;
const px = (v) => v * SCALE;

const UNIT_SLOT = 10;
const BUILDING_SLOT = 10;
const ICON_R = 16;
const LOGI_STROKE = 1;

// Стили локаций берутся из rules.locations[type].render

function routeFor(sourceId, targetId, range) {
  if (!state.routeCache) state.routeCache = {};
  const key = `${sourceId}->${targetId}@${range ?? ""}`;
  if (state.routeCache[key] !== undefined) return state.routeCache[key];
  const r = buildRoute(sourceId, targetId, range);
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
      (b) => b.is_mine && hasTag(b.type, "logistics_center")
    );
    if (hasCenter) {
      const hasGate = loc.buildings.some(
        (b) => b.is_mine && hasTag(b.type, "gate")
      );
      res.push({
        id: loc.id,
        x: px(loc.x),
        y: px(loc.y),
        connected: !!loc.logistics_connected,
        hasGate,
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
    const hasGate = other.buildings.some((b) => b.is_mine && hasTag(b.type, "gate"));
    const hasConnectedCenter =
      other.logistics_connected &&
      other.buildings.some((b) => b.is_mine && hasTag(b.type, "logistics_center"));
    if (!hasGate && !hasConnectedCenter) continue;
    const d = Math.hypot(loc.x - other.x, loc.y - other.y);
    if (d <= R2) return true;
  }
  return false;
}

// Группировка R2-окружностей для объединения в одну фигуру:
//   - все компоненты, содержащие врата, объединяются в одну супер-группу
//     (R2-окружности этих компонент рисуются одной маской — «зоны с вратами
//      считаются связанными»);
//   - каждая компонента без врат — отдельная группа (своя маска).
function r2Groups(comps) {
  const gateGroup = [];
  const otherGroups = [];
  for (const comp of comps) {
    const hasGate = comp.some((c) => c.hasGate);
    if (hasGate) {
      gateGroup.push(...comp);
    } else {
      otherGroups.push(comp);
    }
  }
  const groups = [];
  if (gateGroup.length > 0) groups.push(gateGroup);
  for (const g of otherGroups) groups.push(g);
  return groups;
}

function drawR2Groups(root, groups, connectRadius, maskPrefix, stroke, strokeWidth, dash) {
  let maskIndex = 0;
  for (const group of groups) {
    const defs = document.createElementNS(SVG_NS, "defs");
    const mask = document.createElementNS(SVG_NS, "mask");
    const maskId = `${maskPrefix}-${maskIndex++}`;
    mask.setAttribute("id", maskId);
    const bg = document.createElementNS(SVG_NS, "rect");
    bg.setAttribute("x", "-100000");
    bg.setAttribute("y", "-100000");
    bg.setAttribute("width", "200000");
    bg.setAttribute("height", "200000");
    bg.setAttribute("fill", "white");
    mask.appendChild(bg);
    for (const c of group) {
      const inner = document.createElementNS(SVG_NS, "circle");
      inner.setAttribute("cx", c.x);
      inner.setAttribute("cy", c.y);
      inner.setAttribute("r", String(Math.max(0, connectRadius - LOGI_STROKE)));
      inner.setAttribute("fill", "black");
      mask.appendChild(inner);
    }
    defs.appendChild(mask);
    root.appendChild(defs);

    for (const c of group) {
      const circle = document.createElementNS(SVG_NS, "circle");
      circle.setAttribute("cx", c.x);
      circle.setAttribute("cy", c.y);
      circle.setAttribute("r", String(connectRadius));
      circle.setAttribute("fill", "none");
      circle.setAttribute("stroke", stroke);
      circle.setAttribute("stroke-width", String(strokeWidth));
      if (dash) circle.setAttribute("stroke-dasharray", dash);
      circle.setAttribute("mask", `url(#${maskId})`);
      root.appendChild(circle);
    }
  }
}

function drawR1Groups(root, comps, radius, maskPrefix, strokeFor) {
  let maskIndex = 0;
  for (const comp of comps) {
    const defs = document.createElementNS(SVG_NS, "defs");
    const mask = document.createElementNS(SVG_NS, "mask");
    const maskId = `${maskPrefix}-${maskIndex++}`;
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
      circle.setAttribute("stroke", strokeFor(c));
      circle.setAttribute("stroke-width", "1");
      circle.setAttribute("mask", `url(#${maskId})`);
      root.appendChild(circle);
    }
  }
}

function drawLogisticsContours(root) {
  const mode = state.logisticsMode;
  const previewId = state.previewLogistics;
  const radius = logisticsRadius() * SCALE;
  const connectRadius = logisticsConnectRadius() * SCALE;

  const centers = logisticsCentersFor();
  if (previewId) {
    const ploc = state.view.locations.find((l) => l.id === previewId);
    if (ploc) {
      const hasGate = ploc.buildings.some(
        (b) => b.is_mine && hasTag(b.type, "gate")
      );
      centers.push({
        id: ploc.id,
        x: px(ploc.x),
        y: px(ploc.y),
        connected: previewConnectsToGate(previewId),
        hasGate,
        preview: true,
      });
    }
  }
  const comps = componentsOf(centers);
  const r2GroupsList = r2Groups(comps);

  // R1 (только в режиме r1)
  if (mode === "r1") {
    drawR1Groups(
      root,
      comps,
      radius,
      "logi-mask",
      (c) => (c.connected ? "#2e8b57" : "#999999")
    );
  }

  // R2 (только в режиме r2)
  if (mode === "r2") {
    drawR2Groups(
      root,
      r2GroupsList,
      connectRadius,
      "logi-connect-mask",
      "#7a7aff",
      1.5,
      "6 4"
    );
  }

  // Превью при наведении на кнопку стройки — всегда R1+R2 всей сети
  // (в полную силу, не бледно) + R1+R2 превью предполагаемого центра.
  if (previewId) {
    const loc = state.view.locations.find((l) => l.id === previewId);
    if (loc) {
      // Сеть + превью-центр: R1 и R2 сливаются в общие фигуры.
      drawR1Groups(
        root,
        comps,
        radius,
        "logi-preview-mask",
        (c) => (c.connected ? "#2e8b57" : "#999999")
      );
      drawR2Groups(
        root,
        r2GroupsList,
        connectRadius,
        "logi-preview-connect-mask",
        "#7a7aff",
        1.5,
        "6 4"
      );

      // Тонкий пунктирный акцент вокруг превью-центра (без маски).
      const connects = previewConnectsToGate(previewId);
      const r1 = document.createElementNS(SVG_NS, "circle");
      r1.setAttribute("cx", px(loc.x));
      r1.setAttribute("cy", px(loc.y));
      r1.setAttribute("r", String(radius));
      r1.setAttribute("fill", "none");
      r1.setAttribute("stroke", connects ? "#2e8b57" : "#999999");
      r1.setAttribute("stroke-width", "1");
      r1.setAttribute("stroke-dasharray", "2 4");
      root.appendChild(r1);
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

  for (const mv of state.view.moves || []) {
    const from = state.view.locations.find((l) => l.id === mv.from_location_id);
    const to = state.view.locations.find((l) => l.id === mv.to_location_id);
    if (!from || !to) continue;
    const fromPos = mv.from_index >= 0
      ? unitPosByIndex(from, mv.from_index)
      : { x: px(from.x), y: px(from.y) };
    const toPos = mv.to_index >= 0
      ? unitPosByIndex(to, mv.to_index)
      : { x: px(to.x), y: px(to.y) };
    const line = document.createElementNS(SVG_NS, "line");
    line.setAttribute("class", "move-trajectory");
    line.setAttribute("x1", fromPos.x);
    line.setAttribute("y1", fromPos.y);
    line.setAttribute("x2", toPos.x);
    line.setAttribute("y2", toPos.y);
    line.setAttribute("stroke", mv.owner_color || "#888");
    line.setAttribute("stroke-width", mv.is_mine ? "1" : "2");
    line.setAttribute("stroke-dasharray", mv.is_mine ? "2 4" : "5 3");
    line.setAttribute("stroke-opacity", mv.is_mine ? "0.5" : "0.9");
    root.appendChild(line);
  }

  for (const loc of state.view.locations) {
    const cx = px(loc.x);
    const cy = px(loc.y);
    const style = locationRender(loc.type);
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
      ol.setAttribute("fill", loc.gate_color || loc.owner_color || "#888");
      ol.textContent = loc.owner_letter;
      g.appendChild(ol);
    }

    const demolishIds = new Set(
      state.draft.filter((a) => a.kind === "demolish").map((a) => a.target_id)
    );
    const replaceTypesHere = new Set();
    for (const a of state.draft) {
      if (a.kind !== "build_building" || a.location_id !== loc.id) continue;
      const opts = ((rules().buildings || {})[a.type_name] || {}).build_options || [];
      let opt = null;
      if (a.option_index !== undefined && a.option_index !== null) opt = opts[a.option_index];
      else opt = opts.find((o) => (o.replace || []).length > 0);
      if (opt) for (const rt of opt.replace || []) replaceTypesHere.add(rt);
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
      const bcolor = buildingRender(b.type).color || "#2e8b57";
      rect.setAttribute("fill", bcolor);
      rect.setAttribute("fill-opacity", b.is_mine ? "1" : "0.55");
      g.appendChild(rect);
      const willDemolish = b.is_mine && demolishIds.has(b.id);
      const willReplace = b.is_mine && replaceTypesHere.has(b.type);
      if (willDemolish || willReplace) {
        const cxp = bx + 3.5;
        const cyp = by + 3.5;
        const dash = willDemolish ? null : "2 2";
        for (const [dx1, dy1, dx2, dy2] of [[-5, -5, 5, 5], [-5, 5, 5, -5]]) {
          const ln = document.createElementNS(SVG_NS, "line");
          ln.setAttribute("x1", cxp + dx1);
          ln.setAttribute("y1", cyp + dy1);
          ln.setAttribute("x2", cxp + dx2);
          ln.setAttribute("y2", cyp + dy2);
          ln.setAttribute("stroke", willDemolish ? "#ff0000" : "#ff8800");
          ln.setAttribute("stroke-width", "2");
          if (dash) ln.setAttribute("stroke-dasharray", dash);
          if (willDemolish) ln.setAttribute("data-cancel-demolish", b.id);
          g.appendChild(ln);
        }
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
      const ucolor = unitRender(u.type).color || "#1e90ff";
      c.setAttribute("fill", ucolor);
      c.setAttribute("fill-opacity", u.is_mine ? "1" : "0.55");
      g.appendChild(c);
      const willDemolishU = u.is_mine && demolishIds.has(u.id);
      if (willDemolishU) {
        for (const [dx1, dy1, dx2, dy2] of [[-5, -5, 5, 5], [-5, 5, 5, -5]]) {
          const ln = document.createElementNS(SVG_NS, "line");
          ln.setAttribute("x1", pos.x + dx1);
          ln.setAttribute("y1", pos.y + dy1);
          ln.setAttribute("x2", pos.x + dx2);
          ln.setAttribute("y2", pos.y + dy2);
          ln.setAttribute("stroke", "#ff0000");
          ln.setAttribute("stroke-width", "2");
          ln.setAttribute("data-cancel-demolish", u.id);
          g.appendChild(ln);
        }
      }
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

  // Маршруты юнитов (из view). Не рисуем старый маршрут, если у юнита
  // есть новый приказ move_unit в черновике — новый перекрывает старый.
  const draftMoveUnitIds = new Set(
    state.draft
      .filter((a) => a.kind === "move_unit")
      .map((a) => a.unit_id)
  );
  for (const loc of state.view.locations) {
    const units = sortedUnits(loc);
    for (const u of units) {
      if (!u.route || u.route.length === 0) continue;
      if (draftMoveUnitIds.has(u.id)) continue;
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
      const unit = src.units.find((u) => u.id === state.pendingMove.unitId);
      const unitSt = unit ? ((rules().units && rules().units[unit.type]) || {}) : {};
      const unitRange = unitSt.range !== undefined ? unitSt.range : defaultUnitRange();
      const c = document.createElementNS(SVG_NS, "circle");
      c.setAttribute("class", "move-radius");
      c.setAttribute("cx", px(src.x));
      c.setAttribute("cy", px(src.y));
      c.setAttribute("r", String(unitRange * SCALE));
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
    const unitSt = unit ? ((rules().units && rules().units[unit.type]) || {}) : {};
    const unitRange = unitSt.range !== undefined ? unitSt.range : defaultUnitRange();
    const route = routeFor(src.id, dst.id, unitRange);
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
      const unitSt = unit ? ((rules().units && rules().units[unit.type]) || {}) : {};
      const unitRange = unitSt.range !== undefined ? unitSt.range : defaultUnitRange();
      const route = routeFor(src.id, dst.id, unitRange);
      if (route.length > 0) {
        const pts = [{ x: from.x, y: from.y }];
        for (const rid of route) {
          const rl = state.view.locations.find((l) => l.id === rid);
          if (rl) pts.push({ x: px(rl.x), y: px(rl.y) });
        }
        drawPolyline(root, pts);
      } else {
        const d = Math.hypot(src.x - dst.x, src.y - dst.y);
        if (d <= defaultUnitRange()) {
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
  clearAndRender();
  window.dispatchEvent(new CustomEvent("map-rendered"));
  window.dispatchEvent(new CustomEvent("draft-updated"));
}