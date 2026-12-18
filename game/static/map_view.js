// static/map_view.js
import { state } from "./state.js";
import { SCALE } from "./map_render.js";

const MAX_SCALE = 4.0;
// Поля вокруг контента карты (в единицах viewBox), чтобы иконки локаций,
// здания, юниты и подписи у краёв не обрезались.
const MARGIN = 48;

let dragging = false;
let dragStart = { x: 0, y: 0 };
let dragOffsetStart = { x: 0, y: 0 };

function getMetrics() {
  const pane = document.querySelector(".map-pane");
  const svg = document.querySelector("svg.map");
  if (!pane || !svg) return null;
  const paneRect = pane.getBoundingClientRect();
  const vb = svg.viewBox.baseVal;
  const baseW = vb && vb.width ? vb.width : 800;
  const baseH = vb && vb.height ? vb.height : 800;
  const effScale = Math.min(paneRect.width / baseW, paneRect.height / baseH);
  const padX = (paneRect.width - baseW * effScale) / 2;
  const padY = (paneRect.height - baseH * effScale) / 2;

  const mapW = (state.view?.map_width || 0) * SCALE;
  const mapH = (state.view?.map_height || 0) * SCALE;
  return { paneRect, baseW, baseH, effScale, padX, padY, mapW, mapH };
}

function minScaleForFit(m) {
  if (!m || !m.mapW || !m.mapH) return 1.0;
  const contentW = m.mapW + 2 * MARGIN;
  const contentH = m.mapH + 2 * MARGIN;
  const fitW = m.baseW / contentW;
  const fitH = m.baseH / contentH;
  return Math.min(1.0, fitW, fitH);
}

function clampOffset() {
  const m = getMetrics();
  if (!m) return;
  const { paneRect, effScale, padX, padY, mapW, mapH } = m;

  const { scale } = state.mapView;
  // Контент с полями: x in [-MARGIN, mapW + MARGIN], y in [-MARGIN, mapH + MARGIN].
  const contentX0 = -MARGIN;
  const contentX1 = mapW + MARGIN;
  const contentY0 = -MARGIN;
  const contentY1 = mapH + MARGIN;

  const maxOffsetX = -padX / effScale - contentX0 * scale;
  const minOffsetX = (paneRect.width - padX) / effScale - contentX1 * scale;
  const maxOffsetY = -padY / effScale - contentY0 * scale;
  const minOffsetY = (paneRect.height - padY) / effScale - contentY1 * scale;

  if (minOffsetX > maxOffsetX) {
    state.mapView.offsetX = (minOffsetX + maxOffsetX) / 2;
  } else {
    state.mapView.offsetX = Math.min(maxOffsetX, Math.max(minOffsetX, state.mapView.offsetX));
  }
  if (minOffsetY > maxOffsetY) {
    state.mapView.offsetY = (minOffsetY + maxOffsetY) / 2;
  } else {
    state.mapView.offsetY = Math.min(maxOffsetY, Math.max(minOffsetY, state.mapView.offsetY));
  }
}

export function applyMapTransform() {
  clampOffset();
  const svg = document.querySelector("svg.map");
  if (!svg) return;
  const g = svg.querySelector("g.map-root");
  const { scale, offsetX, offsetY } = state.mapView;
  if (g) {
    g.setAttribute(
      "transform",
      `translate(${offsetX} ${offsetY}) scale(${scale})`
    );
  }
}

export function bindMapView() {
  const pane = document.querySelector(".map-pane");
  const svg = document.querySelector("svg.map");
  if (!pane || !svg) return;

  const m0 = getMetrics();
  if (m0) {
    const fit = minScaleForFit(m0);
    if (state.mapView.scale < fit) state.mapView.scale = fit;
  }

  pane.addEventListener("wheel", (ev) => {
    ev.preventDefault();
    const m = getMetrics();
    if (!m) return;
    const rect = pane.getBoundingClientRect();
    const mx = ev.clientX - rect.left;
    const my = ev.clientY - rect.top;

    const oldScale = state.mapView.scale;
    const factor = ev.deltaY < 0 ? 1.1 : 1 / 1.1;
    const fit = minScaleForFit(m);
    const newScale = Math.min(MAX_SCALE, Math.max(fit, oldScale * factor));
    if (newScale === oldScale) return;

    const xView = (mx - m.padX) / m.effScale;
    const yView = (my - m.padY) / m.effScale;
    const xContent = (xView - state.mapView.offsetX) / oldScale;
    const yContent = (yView - state.mapView.offsetY) / oldScale;

    state.mapView.scale = newScale;
    state.mapView.offsetX = xView - xContent * newScale;
    state.mapView.offsetY = yView - yContent * newScale;
    applyMapTransform();
  }, { passive: false });

  pane.addEventListener("mousedown", (ev) => {
    if (ev.button !== 0) return;
    if (ev.target.closest("[data-location-id], [data-unit-id], [data-building-id], [data-site-id], [data-battle-location-id]")) {
      return;
    }
    dragging = true;
    dragStart = { x: ev.clientX, y: ev.clientY };
    dragOffsetStart = { x: state.mapView.offsetX, y: state.mapView.offsetY };
    ev.preventDefault();
  });

  document.addEventListener("mousemove", (ev) => {
    if (!dragging) return;
    const m = getMetrics();
    if (!m) return;
    const dx = (ev.clientX - dragStart.x) / m.effScale;
    const dy = (ev.clientY - dragStart.y) / m.effScale;
    state.mapView.offsetX = dragOffsetStart.x + dx;
    state.mapView.offsetY = dragOffsetStart.y + dy;
    applyMapTransform();
  });

  document.addEventListener("mouseup", () => {
    dragging = false;
    applyMapTransform();
  });

  applyMapTransform();
  window.addEventListener("map-rendered", applyMapTransform);
  window.addEventListener("resize", () => {
    const m = getMetrics();
    if (m) {
      const fit = minScaleForFit(m);
      if (state.mapView.scale < fit) state.mapView.scale = fit;
    }
    applyMapTransform();
  });
}