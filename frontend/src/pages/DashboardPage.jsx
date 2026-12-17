import { lazy, Suspense, useCallback, useState } from "react";
import AnalysisProgress from "../components/AnalysisProgress";
import CheckpointTable from "../components/CheckpointTable";
import ExportButton from "../components/ExportButton";
import RecommendationPanel from "../components/RecommendationPanel";
import RouteComparison from "../components/RouteComparison";
import RouteForm from "../components/RouteForm";
import { SkeletonMap, SkeletonRouteCards } from "../components/SkeletonResults";

// The map and chart libraries are large; load them after the form is on screen.
const MapPanel = lazy(() => import("../components/MapPanel"));
const RiskMilesChart = lazy(() => import("../components/RiskMilesChart"));

export default function DashboardPage({ planner }) {
  const { form, setForm, result, loading, error, analyze, selected, setSelected } = planner;
  const [focus, setFocus] = useState(null);
  const focusCheckpoint = useCallback((number) => setFocus({ route: selected, number }), [selected]);
  const weatherUrl = result?.providers.weather === "WeatherAPI" ? "https://www.weatherapi.com/" : "https://open-meteo.com/";

  return (
    <div className="grid items-start gap-4 lg:grid-cols-[320px_minmax(0,1fr)]">
      <aside className="space-y-3 lg:sticky lg:top-4">
        <RouteForm form={form} onChange={setForm} onSubmit={analyze} loading={loading} serverErrors={error?.fields ?? {}} />
        {result && (
          <div className="flex items-center justify-between px-1">
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Routing: {result.providers.routing} · Weather: <a className="underline" href={weatherUrl} target="_blank" rel="noreferrer">{result.providers.weather}</a> · Search: {result.providers.geocoding}
            </p>
            <ExportButton result={result} />
          </div>
        )}
      </aside>
      <div className="min-w-0 space-y-4">
        {error && (
          <div role="alert" className="animate-fadeInUp rounded-xl border border-red-300 bg-red-50 p-4 text-sm text-red-900 dark:border-red-800 dark:bg-red-950/50 dark:text-red-300">
            <strong>Analysis failed.</strong> {error.message}
            {result && " The results below are from your previous search."}
          </div>
        )}
        {loading && <AnalysisProgress />}
        {result && (
          <div className="animate-fadeInUp">
            <RecommendationPanel recommendation={result.recommendation} routes={result.routes} />
          </div>
        )}
        {result?.warnings.map((warning) => (
          <p key={warning} className="animate-fadeInUp rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-sm text-amber-900 dark:border-amber-700 dark:bg-amber-900/30 dark:text-amber-200">{warning}</p>
        ))}
        {!result && !loading && (
          <div className="card-glass p-6 text-center">
            <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-teal-50 dark:bg-teal-900/40">
              <svg className="h-6 w-6 text-teal-700 dark:text-teal-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="1.5">
                <path d="M9 20l-5.447-2.724A1 1 0 013 16.382V5.618a1 1 0 011.447-.894L9 7m0 13l6-3m-6 3V7m6 10l4.553 2.276A1 1 0 0021 18.382V7.618a1 1 0 00-.553-.894L15 4m0 13V4m0 0L9 7" />
              </svg>
            </div>
            <p className="text-sm font-medium text-slate-700 dark:text-slate-300">Plan a weather-aware route</p>
            <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
              Enter a trip to compare up to three routes by the weather your truck will meet at each point, adjusted for load weight.
            </p>
          </div>
        )}
        <Suspense fallback={<SkeletonMap />}>
          <div className={result ? "animate-fadeInUp-delay-1" : ""}>
            <MapPanel result={result} selected={selected} onSelect={setSelected} focus={focus} />
          </div>
        </Suspense>
        {result && (
          <>
            <div className="animate-fadeInUp-delay-1">
              <RouteComparison routes={result.routes} selected={selected} onSelect={setSelected} />
            </div>
            <div className="animate-fadeInUp-delay-2">
              <Suspense fallback={null}><RiskMilesChart routes={result.routes} /></Suspense>
            </div>
            <div className="animate-fadeInUp-delay-2">
              <CheckpointTable routes={result.routes} selected={selected} onSelect={setSelected} onFocus={focusCheckpoint} />
            </div>
          </>
        )}
      </div>
    </div>
  );
}
