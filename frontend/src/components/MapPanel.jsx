import { useState } from "react";
import { useForecast } from "../hooks/useForecast";
import { duration, miles } from "../utils/format";
import { ROUTE_COLORS } from "../utils/risk";
import ForecastSlider from "./ForecastSlider";
import RouteMap from "./RouteMap";

export default function MapPanel({ result, selected, onSelect, focus }) {
  const [hour, setHour] = useState(0);
  const [metric, setMetric] = useState("risk");
  const [showHeat, setShowHeat] = useState(true);
  const [showCheckpoints, setShowCheckpoints] = useState(true);
  const forecast = useForecast(result?.routes[selected]?.id);

  return (
    <section className="card overflow-hidden">
      <div className="relative">
        <RouteMap result={result} selected={selected} onSelect={onSelect} focus={focus} corridor={forecast.data}
          metric={metric} hour={hour} showHeat={showHeat} showCheckpoints={showCheckpoints} />
        {result && (
          <div className="absolute left-2 right-12 top-2 flex flex-wrap gap-1.5">
            {result.routes.map((route) => (
              <button key={route.id} type="button" onClick={() => onSelect(route.index)} aria-pressed={route.index === selected}
                className={`rounded-lg border bg-white/95 dark:bg-dark-800/95 px-2.5 py-1 text-left text-xs shadow ${route.index === selected ? "border-navy-900 dark:border-teal-500" : "border-transparent"}`}>
                <span className="flex items-center gap-1.5 font-bold dark:text-white">
                  <span aria-hidden className="h-1.5 w-4 rounded-full" style={{ background: ROUTE_COLORS[route.index] }} />
                  {route.name}{route.recommended && <span className="text-teal-700 dark:text-teal-400">★ Recommended</span>}
                </span>
                <span className="text-slate-500 dark:text-slate-400">{miles(route.distance_miles)} · {duration(route.duration_seconds)}</span>
              </button>
            ))}
          </div>
        )}
      </div>
      {result && (
        <>
          <div className="flex gap-4 border-t border-slate-200 dark:border-dark-600 px-3 pt-2 text-sm dark:text-slate-300">
            <label className="flex items-center gap-2"><input type="checkbox" checked={showHeat} onChange={(e) => setShowHeat(e.target.checked)} className="accent-teal-600" /> Heatmap ({result.routes[selected].name})</label>
            <label className="flex items-center gap-2"><input type="checkbox" checked={showCheckpoints} onChange={(e) => setShowCheckpoints(e.target.checked)} className="accent-teal-600" /> Checkpoints</label>
          </div>
          <ForecastSlider corridor={forecast.data} loading={forecast.loading} error={forecast.error}
            hour={hour} onHour={setHour} metric={metric} onMetric={setMetric} />
        </>
      )}
    </section>
  );
}
