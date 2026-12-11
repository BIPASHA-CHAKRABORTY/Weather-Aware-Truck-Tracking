import { RiskBadge } from "../components/RiskBadge";

const TABLE = [
  ["Wind (mph)", "below 25", "25 to <35", "35 to <45", "45 to <55", "55 and above"],
  ["Rain (in/hr)", "below 0.10", "0.10 to <0.25", "0.25 to <0.50", "0.50 to 1.00", "above 1.00"],
  ["Snow (in/hr)", "below 0.5", "0.5 to <1.0", "1.0 to <2.0", "2.0 to 3.0", "above 3.0"],
];

const Section = ({ title, children }) => (
  <section>
    <h2 className="mb-2 font-bold text-navy-900 dark:text-white">{title}</h2>
    <div className="space-y-2 text-sm leading-6 text-slate-700 dark:text-slate-300">{children}</div>
  </section>
);

export default function MethodologyPage() {
  return (
    <article className="card mx-auto max-w-4xl space-y-6 p-6">
      <Section title="Weather thresholds">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[600px] text-left">
            <thead>
              <tr>
                <th className="py-1 dark:text-slate-200">Condition</th>
                {[0, 1, 2, 3, 4].map((level) => <th key={level} className="py-1"><RiskBadge level={level} /></th>)}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-dark-600">
              {TABLE.map((row) => <tr key={row[0]}>{row.map((cell) => <td key={cell} className="py-1.5 dark:text-slate-300">{cell}</td>)}</tr>)}
            </tbody>
          </table>
        </div>
      </Section>
      <Section title="Load rules">
        <p>Wind of 55 mph or more is No Travel for any load. Wind of 45 to under 55 mph with a load over 30,000 lb is No Travel. Wind of 35 to under 45 mph with a load over 40,000 lb is Severe. A checkpoint's overall risk is the highest of wind, rain and snow.</p>
      </Section>
      <Section title="Arrival times and forecasts">
        <p>Arrival at each checkpoint comes from the routing provider's travel time along the road, interpolated to that point. Driver rest breaks are not added. Wind is the forecast at the nearest hour; rain and snow are the totals for the hour containing the arrival. Sustained wind is classified; gusts are shown for information.</p>
      </Section>
      <Section title="Risk miles">
        <p>Each checkpoint stands for the road halfway to its neighbours, so segment lengths add up to the route distance exactly. Average risk is the distance-weighted mean on a 0 (Low) to 4 (No Travel) scale over miles that have a forecast.</p>
      </Section>
      <Section title="Choosing a route">
        <p>Routes are ordered by fewest Severe miles, then fewest High miles, then lowest average risk, then shortest travel time. Before that ordering, a route with any No Travel miles is excluded from recommendation, and a route with missing forecast data ranks behind fully forecast routes.</p>
      </Section>
      <Section title="Limits">
        <p>This is a planning aid, not a safety guarantee. Forecasts change; check official road and weather advisories before and during a trip. Routing does not account for bridge heights, hazmat rules or hours-of-service limits.</p>
      </Section>
    </article>
  );
}
