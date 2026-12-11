import { useEffect, useState } from "react";

const STEPS = [
  { label: "Geocoding locations", icon: "🔍" },
  { label: "Calculating truck routes", icon: "🛣️" },
  { label: "Sampling weather at checkpoints", icon: "🌦️" },
  { label: "Assessing risk & ranking routes", icon: "📊" },
];

export default function AnalysisProgress() {
  const [step, setStep] = useState(0);

  useEffect(() => {
    const timers = STEPS.map((_, i) =>
      setTimeout(() => setStep(i), i === 0 ? 0 : i * 2500 + Math.random() * 800)
    );
    return () => timers.forEach(clearTimeout);
  }, []);

  const progress = ((step + 1) / STEPS.length) * 100;

  return (
    <div className="card overflow-hidden p-5 animate-fadeInUp">
      <div className="mb-4 flex items-center gap-3">
        <span className="relative flex h-8 w-8 items-center justify-center">
          <span className="absolute h-full w-full animate-ping rounded-full bg-teal-600/30" />
          <span className="relative h-5 w-5 animate-spin rounded-full border-2 border-teal-700 border-t-transparent dark:border-teal-500 dark:border-t-transparent" />
        </span>
        <div>
          <p className="text-sm font-semibold text-navy-900 dark:text-white">Analyzing routes…</p>
          <p className="text-xs text-slate-500 dark:text-slate-400">Long trips can take a minute</p>
        </div>
      </div>

      {/* Progress bar */}
      <div className="mb-4 h-1.5 overflow-hidden rounded-full bg-slate-200 dark:bg-dark-600">
        <div className="h-full rounded-full bg-gradient-to-r from-teal-600 to-teal-500 transition-all duration-700 ease-out"
          style={{ width: `${progress}%` }} />
      </div>

      {/* Steps */}
      <div className="space-y-2">
        {STEPS.map((s, i) => (
          <div key={i} className={`flex items-center gap-3 rounded-lg px-3 py-2 text-sm transition-all duration-300 ${
            i < step ? "text-slate-400 dark:text-slate-500"
            : i === step ? "bg-teal-50 font-medium text-teal-800 dark:bg-teal-900/30 dark:text-teal-300"
            : "text-slate-400 dark:text-slate-600"
          }`}>
            <span className="w-5 text-center">
              {i < step ? (
                <svg className="h-4 w-4 text-teal-600 dark:text-teal-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="3"><path d="M5 13l4 4L19 7" /></svg>
              ) : i === step ? (
                <span className="text-sm">{s.icon}</span>
              ) : (
                <span className="inline-block h-1.5 w-1.5 rounded-full bg-current" />
              )}
            </span>
            {s.label}
          </div>
        ))}
      </div>
    </div>
  );
}
