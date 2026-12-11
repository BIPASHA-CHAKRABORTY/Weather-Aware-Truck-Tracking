import { Bar, BarChart, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { miles } from "../utils/format";
import { NO_DATA, RISK_LEVELS } from "../utils/risk";

export default function RiskMilesChart({ routes }) {
  const series = [...RISK_LEVELS, NO_DATA];
  const data = routes.map((route) => ({ name: route.name, ...route.risk_miles, unavailable: route.unknown_miles }));
  return (
    <section className="card p-4">
      <h3 className="mb-2 text-sm font-bold text-navy-900 dark:text-white">Miles by risk level</h3>
      <ResponsiveContainer width="100%" height={60 + routes.length * 48}>
        <BarChart data={data} layout="vertical" margin={{ left: 0, right: 12 }}>
          <XAxis type="number" tick={{ fontSize: 11, fill: "currentColor" }} unit=" mi" domain={[0, "dataMax"]} tickFormatter={(v) => Math.round(v)} className="text-slate-600 dark:text-slate-400" />
          <YAxis type="category" dataKey="name" width={64} tick={{ fontSize: 12, fill: "currentColor" }} className="text-slate-700 dark:text-slate-300" />
          <Tooltip formatter={(v) => miles(v, 1)} contentStyle={{ backgroundColor: "var(--tooltip-bg, #fff)", border: "1px solid var(--tooltip-border, #e2e8f0)", color: "var(--tooltip-text, #1e293b)" }} />
          <Legend wrapperStyle={{ fontSize: 12 }} itemSorter={null} formatter={(label) => <span className="text-slate-600 dark:text-slate-400">{label}</span>} />
          {series.map((level) => (
            <Bar key={level.key} dataKey={level.key} name={level.label} stackId="risk" fill={level.color}
              stroke="var(--bar-stroke, #fff)" strokeWidth={1} barSize={22} isAnimationActive={false} />
          ))}
        </BarChart>
      </ResponsiveContainer>
    </section>
  );
}
