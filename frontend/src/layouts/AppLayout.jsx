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

export default function AppLayout({ status }) {
  return (
    <div className="min-h-screen">
      <header className="bg-navy-900">
        <div className="mx-auto flex max-w-[1500px] flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
          <span className="flex items-center gap-2 text-lg font-bold text-white">
            <img src="/favicon.svg" alt="" className="h-7 w-7" /> WeatherRoute
          </span>
          <nav className="flex gap-1" aria-label="Main">
            <NavLink to="/" end className={link}>Dashboard</NavLink>
            <NavLink to="/methodology" className={link}>How risk is calculated</NavLink>
          </nav>
          <span className="ml-auto"><ConnectionStatus status={status} /></span>
        </div>
      </header>
      <main className="mx-auto max-w-[1500px] p-4">
        <Outlet />
      </main>
    </div>
  );
}
