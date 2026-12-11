import { useEffect, useState } from "react";
import { time } from "../utils/format";
import { INTENSITY_RAMP, METRICS, NO_DATA, RISK_LEVELS } from "../utils/risk";

export default function ForecastSlider({ corridor, hour, onHour, metric, onMetric, loading, error }) {
  const [playing, setPlaying] = useState(false);
  const max = corridor?.max_offset_hours ?? 48;

  useEffect(() => {
    if (!playing) return undefined;
    const timer = setInterval(() => onHour((h) => (h >= max ? 0 : h + 1)), 350);
    return () => clearInterval(timer);
  }, [playing, max, onHour]);

  const when = corridor ? new Date(new Date(corridor.departure).getTime() + hour * 3600000).toISOString() : null;
  const unknown = corridor ? corridor.segments.filter((s) => s.risk[hour] === null).length : 0;
  const worst = corridor ? Math.max(-1, ...corridor.segments.map((s) => s.risk[hour] ?? -1)) : -1;
  const spec = METRICS[metric];

  return (
    <div className="space-y-3 border-t border-slate-200 p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex gap-1 rounded-lg bg-slate-100 p-1" role="group" aria-label="Heatmap variable">
          {Object.entries(METRICS).map(([key, m]) => (
            <button key={key} type="button" aria-pressed={metric === key} onClick={() => onMetric(key)}
              className={`rounded-md px-3 py-1 text-xs font-semibold ${metric === key ? "bg-white text-teal-700 shadow-sm" : "text-slate-500"}`}>
              {m.label}
            </button>
          ))}
        </div>
        <p className="text-sm" aria-live="polite">
          <strong>Departure +{hour}h</strong>
          {when && <span className="text-slate-500"> · {time(when)}</span>}
          {worst >= 0 && <span className="text-slate-500"> · worst on corridor: {RISK_LEVELS[worst].label}</span>}
        </p>
      </div>
      <div className="flex items-center gap-3">
        <button type="button" onClick={() => setPlaying((p) => !p)} disabled={!corridor}
          className="w-16 rounded-md border border-slate-300 py-1 text-xs font-semibold hover:bg-slate-50 disabled:opacity-40">
          {playing ? "Pause" : "Play"}
        </button>
        <input type="range" min="0" max={max} step="1" value={hour} disabled={!corridor} aria-label="Forecast hour offset"
          className="w-full accent-teal-700" onChange={(e) => onHour(Number(e.target.value))} />
        <span className="text-xs text-slate-500">{max}h</span>
      </div>
      {loading && <p className="text-xs text-slate-500">Loading corridor forecast…</p>}
      {error && <p className="field-error">{error}</p>}
      {unknown > 0 && (
        <p className="rounded-md bg-amber-50 px-3 py-1.5 text-xs text-amber-900">
          No forecast for {unknown === corridor.segments.length ? "this hour" : `${unknown} of ${corridor.segments.length} segments`} (grey dashes). Unavailable does not mean safe.
        </p>
      )}
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-600">
        {metric === "risk" ? (
          RISK_LEVELS.map((l) => <Swatch key={l.key} color={l.color} label={l.label} />)
        ) : (
          <span className="flex items-center gap-2">
            0 <span className="h-2.5 w-32 rounded" style={{ background: `linear-gradient(to right, ${INTENSITY_RAMP.join(",")})` }} />
            {spec.max}+ {spec.unit}
          </span>
        )}
        <Swatch color={NO_DATA.color} label={NO_DATA.label} />
        <span className="text-slate-400">Dots: weather when the truck arrives. Glow: weather at the slider time.</span>
      </div>
    </div>
  );
}

const Swatch = ({ color, label }) => (
  <span className="flex items-center gap-1.5">
    <span aria-hidden className="h-2.5 w-2.5 rounded-full" style={{ background: color }} />
    {label}
  </span>
);
