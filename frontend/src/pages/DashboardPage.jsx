import { lazy, Suspense, useCallback, useState } from "react";
import CheckpointTable from "../components/CheckpointTable";
import RecommendationPanel from "../components/RecommendationPanel";
import RouteComparison from "../components/RouteComparison";
import RouteForm from "../components/RouteForm";

// The map and chart libraries are large; load them after the form is on screen.
const MapPanel = lazy(() => import("../components/MapPanel"));
const RiskMilesChart = lazy(() => import("../components/RiskMilesChart"));

export default function DashboardPage({ planner }) {
  const { form, setForm, result, loading, error, analyze, selected, setSelected } = planner;
  const [focus, setFocus] = useState(null);
  const focusCheckpoint = useCallback((number) => setFocus({ route: selected, number }), [selected]);

  return (
    <div className="grid items-start gap-4 lg:grid-cols-[320px_minmax(0,1fr)]">
      <aside className="space-y-3 lg:sticky lg:top-4">
        <RouteForm form={form} onChange={setForm} onSubmit={analyze} loading={loading} serverErrors={error?.fields ?? {}} />
        {result && (
          <p className="px-1 text-xs text-slate-500">
            Routing: {result.providers.routing} · Weather: <a className="underline" href="https://open-meteo.com/" target="_blank" rel="noreferrer">Open-Meteo</a> · Search: {result.providers.geocoding}
          </p>
        )}
      </aside>
      <div className="min-w-0 space-y-4">
        {error && (
          <div role="alert" className="rounded-xl border border-red-300 bg-red-50 p-4 text-sm text-red-900">
            <strong>Analysis failed.</strong> {error.message}
            {result && " The results below are from your previous search."}
          </div>
        )}
        {loading && (
          <div role="status" className="card flex items-center gap-3 p-4 text-sm">
            <span className="h-5 w-5 animate-spin rounded-full border-2 border-teal-700 border-t-transparent" />
            Finding routes and checking the forecast at each arrival time. Long trips can take a minute.
          </div>
        )}
        {result && <RecommendationPanel recommendation={result.recommendation} routes={result.routes} />}
        {result?.warnings.map((warning) => (
          <p key={warning} className="rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-900">{warning}</p>
        ))}
        {!result && !loading && (
          <p className="card p-4 text-sm text-slate-600">
            Enter a trip to compare up to three routes by the weather your truck will meet at each point, adjusted for load weight.
          </p>
        )}
        <Suspense fallback={<div className="card grid h-[60vh] place-items-center text-sm text-slate-500">Loading map…</div>}>
          <MapPanel result={result} selected={selected} onSelect={setSelected} focus={focus} />
        </Suspense>
        {result && (
          <>
            <RouteComparison routes={result.routes} selected={selected} onSelect={setSelected} />
            <Suspense fallback={null}><RiskMilesChart routes={result.routes} /></Suspense>
            <CheckpointTable routes={result.routes} selected={selected} onSelect={setSelected} onFocus={focusCheckpoint} />
          </>
        )}
      </div>
    </div>
  );
}
