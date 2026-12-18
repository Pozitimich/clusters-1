// static/map_view.js
import { state } from "./state.js";

const MIN_SCALE = 1.0;
const MAX_SCALE = 4.0;

let dragging = false;
let dragStart = { x: 0, y: 0 };
let dragOffsetStart = { x: 0, y: 0 };

function clampOffset() {
  const pane = document.querySelector(".map-pane");
  const svg = document.querySelector("svg.map");
  if (!pane || !svg) return;
  const paneRect = pane.getBoundingClientRect();
  const vb = svg.viewBox.baseVal;
  const baseW = vb && vb.width ? vb.width : 800;
  const baseH = vb && vb.height ? vb.height : 800;
  const { scale } = state.mapView;
  const scaledW = baseW * scale;
  const scaledH = baseH * scale;

  const minX = Math.min(0, paneRect.width - scaledW);
  const minY = Math.min(0, paneRect.height - scaledH);
  state.mapView.offsetX = Math.min(0, Math.max(minX, state.mapView.offsetX));
  state.mapView.offsetY = Math.min(0, Math.max(minY, state.mapView.offsetY));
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

  pane.addEventListener("wheel", (ev) => {
    ev.preventDefault();
    const rect = pane.getBoundingClientRect();
    const mx = ev.clientX - rect.left;
    const my = ev.clientY - rect.top;
    const oldScale = state.mapView.scale;
    const factor = ev.deltaY < 0 ? 1.1 : 1 / 1.1;
    const newScale = Math.min(MAX_SCALE, Math.max(MIN_SCALE, oldScale * factor));
    const k = newScale / oldScale;
    state.mapView.offsetX = mx - (mx - state.mapView.offsetX) * k;
    state.mapView.offsetY = my - (my - state.mapView.offsetY) * k;
    state.mapView.scale = newScale;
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
    const dx = ev.clientX - dragStart.x;
    const dy = ev.clientY - dragStart.y;
    state.mapView.offsetX = dragOffsetStart.x + dx;
    state.mapView.offsetY = dragOffsetStart.y + dy;
    applyMapTransform();
  });

  document.addEventListener("mouseup", () => {
    dragging = false;
  });
}
