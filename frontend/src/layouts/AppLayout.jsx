import { NavLink, Outlet } from "react-router-dom";

const link = ({ isActive }) => `rounded-md px-3 py-1.5 text-sm font-semibold transition ${isActive ? "bg-white/15 text-white" : "text-slate-300 hover:text-white"}`;

function ConnectionStatus({ status }) {
  const { phase, data } = status;
  const failing = data ? Object.values(data.services).filter((s) => s.last_call_ok === false) : [];
  const [color, text] =
    phase === "offline" ? ["bg-red-500", "API offline"]
    : phase === "checking" ? ["bg-slate-400", "Connecting…"]
    : failing.length ? ["bg-amber-400", `Issue: ${failing.map((s) => s.provider).join(", ")}`]
    : ["bg-emerald-400", "API connected"];
  const detail = data ? Object.entries(data.services).map(([k, s]) => `${k}: ${s.provider}`).join("\n") : "";
  return (
    <span className="flex items-center gap-2 text-xs text-slate-200" title={detail} role="status">
      <span aria-hidden className={`h-2 w-2 rounded-full ${color}`} />
      {text}
    </span>
  );
}

function ThemeToggle({ dark, toggle }) {
  return (
    <button onClick={toggle} aria-label={dark ? "Switch to light mode" : "Switch to dark mode"}
      className="rounded-lg p-2 text-slate-300 transition-all hover:bg-white/10 hover:text-white">
      {dark ? (
        <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
          <circle cx="12" cy="12" r="5" />
          <path d="M12 1v2m0 18v2M4.22 4.22l1.42 1.42m12.72 12.72l1.42 1.42M1 12h2m18 0h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" />
        </svg>
      ) : (
        <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
          <path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z" />
        </svg>
      )}
    </button>
  );
}

export default function AppLayout({ status, theme }) {
  return (
    <div className="min-h-screen transition-colors duration-300">
      <header className="bg-navy-900 dark:bg-dark-800 dark:border-b dark:border-dark-600">
        <div className="mx-auto flex max-w-[1500px] flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
          <span className="flex items-center gap-2 text-lg font-bold text-white">
            <img src="/favicon.svg" alt="" className="h-7 w-7" /> WeatherRoute
          </span>
          <nav className="flex gap-1" aria-label="Main">
            <NavLink to="/" end className={link}>Dashboard</NavLink>
            <NavLink to="/methodology" className={link}>How risk is calculated</NavLink>
          </nav>
          <span className="ml-auto flex items-center gap-3">
            <ConnectionStatus status={status} />
            <ThemeToggle dark={theme.dark} toggle={theme.toggle} />
          </span>
        </div>
      </header>
      <main className="mx-auto max-w-[1500px] p-4">
        <Outlet />
      </main>
    </div>
  );
}
