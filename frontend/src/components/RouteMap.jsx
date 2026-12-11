import * as maplibregl from "maplibre-gl";
import workerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url";
import "maplibre-gl/dist/maplibre-gl.css";
import { useEffect, useRef, useState } from "react";
import { checkpointPopup } from "../utils/popup";
import { NO_DATA, RISK_LEVELS, ROUTE_COLORS, segmentColor } from "../utils/risk";

maplibregl.setWorkerUrl(workerUrl);

const STYLE_URL = import.meta.env.VITE_MAP_STYLE_URL || "https://tiles.openfreemap.org/styles/positron";
const BLANK_STYLE = { version: 8, sources: {}, layers: [{ id: "bg", type: "background", paint: { "background-color": "#e8eef2" } }] };
const EMPTY = { type: "FeatureCollection", features: [] };
const collection = (features) => ({ type: "FeatureCollection", features });
const byLevel = (property, values) => ["match", ["get", property], ...values.flatMap((v, i) => [i, v]), values[0]];

function addLayers(map) {
  for (const id of ["routes", "heat", "checkpoints"]) map.addSource(id, { type: "geojson", data: EMPTY });
  const round = { "line-cap": "round", "line-join": "round" };
  map.addLayer({ id: "heat-glow", type: "line", source: "heat", filter: ["==", ["get", "known"], true], layout: { ...round, "line-sort-key": ["get", "sort"] },
    paint: { "line-color": ["get", "color"], "line-width": 34, "line-blur": 16, "line-opacity": 0.7 } });
  map.addLayer({ id: "heat-missing", type: "line", source: "heat", filter: ["==", ["get", "known"], false],
    paint: { "line-color": NO_DATA.color, "line-width": 22, "line-opacity": 0.55, "line-dasharray": [0.4, 0.35] } });
  map.addLayer({ id: "route-casing", type: "line", source: "routes", layout: { ...round, "line-sort-key": ["get", "sort"] },
    paint: { "line-color": ["case", ["get", "recommended"], "#facc15", "#ffffff"], "line-width": ["case", ["get", "recommended"], 12, ["get", "selected"], 9, 6] } });
  map.addLayer({ id: "route-line", type: "line", source: "routes", layout: { ...round, "line-sort-key": ["get", "sort"] },
    paint: { "line-color": ["get", "color"], "line-width": ["case", ["get", "selected"], 5.5, 3.5], "line-opacity": ["case", ["get", "selected"], 1, 0.75] } });
  map.addLayer({ id: "checkpoint-dot", type: "circle", source: "checkpoints", layout: { "circle-sort-key": ["get", "sort"] },
    paint: {
      "circle-color": byLevel("level", [...RISK_LEVELS.map((l) => l.color), NO_DATA.color]),
      "circle-radius": ["case", ["get", "selected"], ["case", [">=", ["get", "sort"], 102], 7, 5.5], 3.5],
      "circle-stroke-color": "#ffffff",
      "circle-stroke-width": ["case", ["get", "selected"], 2, 1],
    } });
}

function endpointMarker(letter, color, place) {
  const node = document.createElement("div");
  node.textContent = letter;
  node.title = place.label;
  node.style.cssText = `background:${color};color:#fff;font:700 13px system-ui;width:28px;height:28px;border-radius:50%;display:grid;place-items:center;border:3px solid #fff;box-shadow:0 2px 6px rgb(0 0 0/.35)`;
  return new maplibregl.Marker({ element: node }).setLngLat([place.lon, place.lat]);
}

/**
 * Layers are plain GeoJSON rendered by WebGL, so hundreds of checkpoints and
 * slider updates only swap source data; the map is created once.
 */
export default function RouteMap({ result, selected, onSelect, corridor, metric, hour, showHeat, showCheckpoints, focus }) {
  const container = useRef(null);
  const mapRef = useRef(null);
  const popupRef = useRef(null);
  const latest = useRef({});
  const [ready, setReady] = useState(false);
  const [basemapFailed, setBasemapFailed] = useState(false);
  latest.current = { result, onSelect };

  const openPopup = (routeIndex, number) => {
    const route = latest.current.result?.routes[routeIndex];
    const cp = route?.checkpoints[number - 1];
    if (!cp) return;
    popupRef.current?.remove();
    popupRef.current = new maplibregl.Popup({ maxWidth: "270px", offset: 10, anchor: "top" })
      .setLngLat([cp.lon, cp.lat])
      .setDOMContent(checkpointPopup(route.name, cp))
      .addTo(mapRef.current);
  };

  useEffect(() => {
    const map = new maplibregl.Map({ container: container.current, style: STYLE_URL, center: [-96, 39], zoom: 3.4, attributionControl: { compact: true } });
    mapRef.current = map;
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    map.addControl(new maplibregl.ScaleControl({ unit: "imperial" }), "bottom-left");
    let styleLoaded = false;
    let usingFallback = false;
    map.on("style.load", () => {
      styleLoaded = true;
      addLayers(map);
      setReady(true);
    });
    map.on("error", () => {
      if (!styleLoaded && !usingFallback) {
        usingFallback = true;
        setBasemapFailed(true);
        map.setStyle(BLANK_STYLE);
      }
    });
    map.on("click", "checkpoint-dot", (event) => {
      const { route, number } = event.features[0].properties;
      latest.current.onSelect(route);
      openPopup(route, number);
    });
    map.on("click", "route-line", (event) => {
      if (map.queryRenderedFeatures(event.point, { layers: ["checkpoint-dot"] }).length) return;
      latest.current.onSelect(event.features[0].properties.index);
    });
    for (const layer of ["checkpoint-dot", "route-line"]) {
      map.on("mouseenter", layer, () => (map.getCanvas().style.cursor = "pointer"));
      map.on("mouseleave", layer, () => (map.getCanvas().style.cursor = ""));
    }
    return () => map.remove();
  }, []);

  // Fit and place endpoints once per analysis.
  useEffect(() => {
    if (!ready || !result) return undefined;
    const map = mapRef.current;
    const bounds = new maplibregl.LngLatBounds();
    result.routes.forEach((route) => route.geometry.forEach((point) => bounds.extend(point)));
    map.fitBounds(bounds, { padding: { top: 90, bottom: 40, left: 40, right: 50 }, duration: 600 });
    const markers = [
      endpointMarker("A", "#0b2233", result.inputs.origin).addTo(map),
      endpointMarker("B", "#b91c1c", result.inputs.destination).addTo(map),
    ];
    return () => {
      markers.forEach((marker) => marker.remove());
      popupRef.current?.remove();
    };
  }, [ready, result]);

  useEffect(() => {
    if (!ready) return;
    const routes = result?.routes ?? [];
    mapRef.current.getSource("routes").setData(collection(routes.map((route) => ({
      type: "Feature",
      geometry: { type: "LineString", coordinates: route.geometry },
      properties: {
        index: route.index, color: ROUTE_COLORS[route.index], recommended: route.recommended,
        selected: route.index === selected, sort: route.index === selected ? 2 : route.recommended ? 1 : 0,
      },
    }))));
    mapRef.current.getSource("checkpoints").setData(collection(!showCheckpoints ? [] : routes.flatMap((route) =>
      route.checkpoints.map((cp) => ({
        type: "Feature",
        geometry: { type: "Point", coordinates: [cp.lon, cp.lat] },
        properties: {
          route: route.index, number: cp.number, level: cp.overall_risk ?? RISK_LEVELS.length,
          selected: route.index === selected, sort: (route.index === selected ? 100 : 0) + (cp.overall_risk ?? 0),
        },
      })))));
  }, [ready, result, selected, showCheckpoints]);

  useEffect(() => {
    if (!ready) return;
    const segments = showHeat && corridor ? corridor.segments : [];
    mapRef.current.getSource("heat").setData(collection(segments.map((segment) => {
      const color = segmentColor(segment, metric, hour);
      return {
        type: "Feature",
        geometry: { type: "LineString", coordinates: segment.coordinates },
        properties: { color: color ?? NO_DATA.color, known: color !== null, sort: segment.risk[hour] ?? 0 },
      };
    })));
  }, [ready, corridor, metric, hour, showHeat]);

  useEffect(() => {
    if (!ready || !focus) return;
    const cp = latest.current.result?.routes[focus.route]?.checkpoints[focus.number - 1];
    if (!cp) return;
    mapRef.current.easeTo({ center: [cp.lon, cp.lat], zoom: Math.max(mapRef.current.getZoom(), 7), duration: 500,
      offset: [0, -mapRef.current.getContainer().clientHeight * 0.22] }); // leave room for the popup below
    openPopup(focus.route, focus.number);
    container.current.scrollIntoView({ behavior: "smooth", block: "center" });
  }, [ready, focus]);

  return (
    <div className="relative">
      <div ref={container} className="h-[60vh] min-h-[420px] w-full" aria-label="Route map" role="region" />
      {basemapFailed && (
        <p className="absolute bottom-8 left-1/2 -translate-x-1/2 whitespace-nowrap rounded-md bg-amber-100 px-3 py-1 text-xs text-amber-900 shadow">
          Background map unavailable; routes are shown without it.
        </p>
      )}
    </div>
  );
}
