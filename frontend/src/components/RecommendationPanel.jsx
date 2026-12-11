import { average, duration, miles, time } from "../utils/format";
import { StatusPill } from "./RiskBadge";

const TONE = {
  recommended: "border-teal-600 dark:border-teal-500",
  provisional: "border-amber-500",
  do_not_travel: "border-red-700 bg-red-50 dark:bg-red-950/40",
  unavailable: "border-slate-400 bg-slate-50 dark:bg-dark-700",
};

function Stat({ label, value }) {
  return (
    <div>
      <dt className="text-xs text-slate-500 dark:text-slate-400">{label}</dt>
      <dd className="text-lg font-semibold text-navy-900 dark:text-white">{value}</dd>
    </div>
  );
}

export default function RecommendationPanel({ recommendation, routes }) {
  const best = routes.find((r) => r.recommended);
  const unsafe = routes.filter((r) => r.risk_miles.no_travel > 0);
  return (
    <section className={`card border-l-4 p-4 ${TONE[recommendation.status] ?? ""}`} aria-live="polite">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="text-xs font-bold uppercase tracking-wide text-teal-700 dark:text-teal-400">
            {recommendation.status === "do_not_travel" ? "Safety warning" : "Recommendation"}
          </p>
          <h2 className="text-lg font-bold text-navy-900 dark:text-white">{recommendation.headline}</h2>
        </div>
        {best && <StatusPill status={best.safety_status} />}
      </div>
      {best && (
        <dl className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-6">
          <Stat label="Distance" value={miles(best.distance_miles)} />
          <Stat label="Travel time" value={duration(best.duration_seconds)} />
          <Stat label="Arrives" value={<span className="text-sm">{time(best.arrival_time)}</span>} />
          <Stat label="Severe miles" value={miles(best.risk_miles.severe, 1)} />
          <Stat label="High-risk miles" value={miles(best.risk_miles.high, 1)} />
          <Stat label="Average risk (0–4)" value={average(best.average_risk)} />
        </dl>
      )}
      {recommendation.reasons.length > 0 && (
        <ul className="mt-3 list-disc space-y-0.5 pl-5 text-sm text-slate-600 dark:text-slate-400">
          {recommendation.reasons.map((reason) => <li key={reason}>{reason}</li>)}
        </ul>
      )}
      {unsafe.length > 0 && (
        <p className="mt-3 rounded-lg bg-red-100 px-3 py-2 text-sm font-semibold text-red-900 dark:bg-red-900/40 dark:text-red-300">
          No Travel conditions on {unsafe.map((r) => `${r.name} (${miles(r.risk_miles.no_travel, 1)})`).join(", ")}.
        </p>
      )}
    </section>
  );
}
