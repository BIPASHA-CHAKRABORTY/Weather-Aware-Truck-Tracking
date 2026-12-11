// Display metadata only. All classification happens on the backend.
export const RISK_LEVELS = [
  { value: 0, key: "low", label: "Low", color: "#1a9850", text: "#ffffff" },
  { value: 1, key: "moderate", label: "Moderate", color: "#e0ac08", text: "#1f2937" },
  { value: 2, key: "high", label: "High", color: "#e66a0b", text: "#ffffff" },
  { value: 3, key: "severe", label: "Severe", color: "#cc2f2f", text: "#ffffff" },
  { value: 4, key: "no_travel", label: "No Travel", color: "#1f1235", text: "#ffffff" },
];
export const NO_DATA = { value: null, key: "unavailable", label: "No forecast", color: "#94a3b8", text: "#ffffff" };

export const riskMeta = (value) => RISK_LEVELS[value] ?? NO_DATA;

export const STATUS_META = {
  low: { label: "Low risk", color: "#1a9850" },
  moderate: { label: "Moderate risk", color: "#e0ac08" },
  high: { label: "High risk", color: "#e66a0b" },
  severe: { label: "Unsafe: Severe", color: "#cc2f2f" },
  no_travel: { label: "Unsafe: No Travel", color: "#1f1235" },
  incomplete: { label: "Forecast incomplete", color: "#64748b" },
};

export const ROUTE_COLORS = ["#2563eb", "#8b5cf6", "#0f766e"];

// Intensity views of the heatmap: sequential ramp, value at which each is darkest.
export const METRICS = {
  risk: { label: "Risk", unit: "" },
  wind: { label: "Wind", unit: "mph", max: 55, digits: 0 },
  rain: { label: "Rain", unit: "in/hr", max: 1.0, digits: 2 },
  snow: { label: "Snow", unit: "in/hr", max: 3.0, digits: 1 },
};
export const INTENSITY_RAMP = ["#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b"];

export function segmentColor(segment, metric, hour) {
  const value = segment[metric][hour];
  if (value === null || value === undefined) return null;
  if (metric === "risk") return riskMeta(value).color;
  const t = Math.min(value / METRICS[metric].max, 1);
  return INTENSITY_RAMP[Math.round(t * (INTENSITY_RAMP.length - 1))];
}
