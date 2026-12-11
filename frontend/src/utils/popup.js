import { miles, time, value } from "./format";
import { riskMeta } from "./risk";

const el = (tag, text, className) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
};

/** Built with textContent so provider strings are never parsed as HTML. */
export function checkpointPopup(routeName, cp) {
  const root = el("div", undefined, "cp-popup");
  root.append(el("h4", `${routeName} · Checkpoint ${cp.number}`));
  const list = el("dl");
  const reading = (amount, digits, unit, level) => `${value(amount, digits, unit)} · ${riskMeta(level).label}`;
  const rows = [
    ["From origin", miles(cp.mile, 1)],
    ["Lat, lon", `${cp.lat.toFixed(4)}, ${cp.lon.toFixed(4)}`],
    ["Est. arrival", time(cp.eta)],
    ["Wind", reading(cp.wind_mph, 1, "mph", cp.wind_risk)],
    ["Gusts (info)", value(cp.gust_mph, 1, "mph")],
    ["Rain", reading(cp.rain_in, 2, "in/hr", cp.rain_risk)],
    ["Snow", reading(cp.snow_in, 2, "in/hr", cp.snow_risk)],
    ["Overall", riskMeta(cp.overall_risk).label],
  ];
  for (const [term, detail] of rows) list.append(el("dt", term), el("dd", detail));
  root.append(list);
  if (cp.load_warning) root.append(el("div", cp.load_warning, "warn"));
  return root;
}
