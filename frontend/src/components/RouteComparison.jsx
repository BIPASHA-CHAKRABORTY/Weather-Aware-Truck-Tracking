import { average, duration, miles, time } from "../utils/format";
import { ROUTE_COLORS } from "../utils/risk";
import { StatusPill } from "./RiskBadge";

const Row = ({ label, children }) => (
  <div className="flex justify-between gap-3 py-1 text-sm">
    <dt className="text-slate-500 dark:text-slate-400">{label}</dt>
    <dd className="text-right font-medium tabular-nums">{children}</dd>
  </div>
);

export default function RouteComparison({ routes, selected, onSelect }) {
  return (
    <section aria-label="Route comparison" className="grid gap-3 md:grid-cols-3">
      {routes.map((route) => (
        <button key={route.id} type="button" onClick={() => onSelect(route.index)} aria-pressed={selected === route.index}
          className={`card p-4 text-left transition-all hover:border-teal-600 hover:shadow-md dark:hover:border-teal-500 ${selected === route.index ? "ring-2 ring-teal-600 dark:ring-teal-500" : ""}`}>
          <div className="mb-2 flex items-center justify-between gap-2">
            <span className="flex items-center gap-2 font-bold text-navy-900 dark:text-white">
              <span aria-hidden className="h-1.5 w-6 rounded-full" style={{ background: ROUTE_COLORS[route.index] }} />
              {route.name}
            </span>
            <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${route.recommended ? "bg-teal-700 text-white" : "bg-slate-100 text-slate-500 dark:bg-dark-600 dark:text-slate-400"}`}>
              {route.recommended ? "Recommended" : `Rank ${route.rank}`}
            </span>
          </div>
          <StatusPill status={route.safety_status} />
          {route.source === "via_point" && <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">Via detour point</p>}
          <dl className="mt-2 divide-y divide-slate-100 dark:divide-dark-600">
            <Row label="Distance">{miles(route.distance_miles, 1)}</Row>
            <Row label="Travel time">{duration(route.duration_seconds)}</Row>
            <Row label="ETA">{time(route.arrival_time)}</Row>
            <Row label="Checkpoints">{route.checkpoint_count}</Row>
            <Row label="No Travel miles">{miles(route.risk_miles.no_travel, 1)}</Row>
            <Row label="Severe miles">{miles(route.risk_miles.severe, 1)}</Row>
            <Row label="High-risk miles">{miles(route.risk_miles.high, 1)}</Row>
            <Row label="Average risk (0–4)">{average(route.average_risk)}</Row>
            {route.unknown_miles > 0.05 && <Row label="No forecast">{miles(route.unknown_miles, 1)}</Row>}
          </dl>
        </button>
      ))}
    </section>
  );
}
