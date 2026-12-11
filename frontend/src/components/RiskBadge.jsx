import { riskMeta, STATUS_META } from "../utils/risk";

export function RiskBadge({ level }) {
  const meta = riskMeta(level);
  return (
    <span className="inline-block whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-semibold" style={{ background: meta.color, color: meta.text }}>
      {meta.label}
    </span>
  );
}

export function StatusPill({ status }) {
  const meta = STATUS_META[status];
  return (
    <span className="inline-flex items-center gap-1.5 whitespace-nowrap text-xs font-semibold">
      <span aria-hidden className="h-2.5 w-2.5 rounded-full" style={{ background: meta.color }} />
      {meta.label}
    </span>
  );
}
