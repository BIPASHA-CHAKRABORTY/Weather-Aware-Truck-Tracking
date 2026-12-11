import { memo, useState } from "react";
import { miles, time, value } from "../utils/format";
import { RiskBadge } from "./RiskBadge";

function Reading({ amount, digits, unit, level }) {
  return (
    <div className="flex items-center gap-2">
      <span className="w-20 tabular-nums">{value(amount, digits, unit)}</span>
      {level !== null && <RiskBadge level={level} />}
    </div>
  );
}

function CheckpointTable({ routes, selected, onSelect, onFocus }) {
  const [hazardsOnly, setHazardsOnly] = useState(false);
  const route = routes[selected];
  const rows = route.checkpoints.filter((cp) => !hazardsOnly || cp.overall_risk === null || cp.overall_risk >= 1);
  return (
    <section className="card overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 dark:border-dark-600 p-3">
        <div className="flex gap-1" role="tablist" aria-label="Route">
          {routes.map((r) => (
            <button key={r.id} role="tab" aria-selected={r.index === selected} onClick={() => onSelect(r.index)}
              className={`rounded-md px-3 py-1.5 text-sm font-semibold ${r.index === selected ? "bg-navy-900 text-white dark:bg-teal-600" : "text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-dark-600"}`}>
              {r.name}
            </button>
          ))}
        </div>
        <label className="flex items-center gap-2 text-sm dark:text-slate-300">
          <input type="checkbox" checked={hazardsOnly} onChange={(e) => setHazardsOnly(e.target.checked)} className="accent-teal-600" />
          Hazards and gaps only
        </label>
      </div>
      <div className="max-h-[28rem] overflow-auto">
        <table className="w-full min-w-[860px] text-sm">
          <thead className="sticky top-0 bg-slate-50 dark:bg-dark-700 text-left text-xs uppercase text-slate-500 dark:text-slate-400">
            <tr>
              {["#", "Distance", "Arrival", "Wind", "Rain", "Snow", "Overall", "Load warning"].map((h) => (
                <th key={h} className="px-3 py-2 font-semibold">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-dark-600">
            {rows.map((cp) => (
              <tr key={cp.number} className="hover:bg-teal-50 dark:hover:bg-dark-600/50">
                <td className="px-3 py-2">
                  <button type="button" className="font-semibold text-teal-700 dark:text-teal-400 underline" onClick={() => onFocus(cp.number)} title="Show on map">
                    {cp.number}
                  </button>
                </td>
                <td className="px-3 py-2 tabular-nums dark:text-slate-200">{miles(cp.mile, 1)}</td>
                <td className="whitespace-nowrap px-3 py-2 dark:text-slate-200">{time(cp.eta)}</td>
                <td className="px-3 py-2 dark:text-slate-200"><Reading amount={cp.wind_mph} digits={1} unit="mph" level={cp.wind_risk} /></td>
                <td className="px-3 py-2 dark:text-slate-200"><Reading amount={cp.rain_in} digits={2} unit="in/hr" level={cp.rain_risk} /></td>
                <td className="px-3 py-2 dark:text-slate-200"><Reading amount={cp.snow_in} digits={2} unit="in/hr" level={cp.snow_risk} /></td>
                <td className="px-3 py-2"><RiskBadge level={cp.overall_risk} /></td>
                <td className="max-w-xs px-3 py-2 text-xs text-red-800 dark:text-red-400">{cp.load_warning ?? ""}</td>
              </tr>
            ))}
            {!rows.length && (
              <tr><td colSpan="8" className="px-3 py-6 text-center text-slate-500 dark:text-slate-400">No hazards: every checkpoint on this route is Low risk.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export default memo(CheckpointTable);
