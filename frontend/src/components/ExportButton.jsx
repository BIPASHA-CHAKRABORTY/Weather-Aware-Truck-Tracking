import { miles, duration, time, average, value } from "../utils/format";
import { riskMeta, STATUS_META } from "../utils/risk";

function generateReport(result) {
  const best = result.routes.find((r) => r.recommended);
  const rec = result.recommendation;
  const weatherProvider = result.providers.weather;
  const weatherUrl = weatherProvider === "WeatherAPI" ? "weatherapi.com" : "open-meteo.com";

  const routeRows = result.routes.map((route) => `
    <tr style="${route.recommended ? 'background:#eaf6f5;font-weight:600;' : ''}">
      <td style="padding:8px 12px;border-bottom:1px solid #e2e8f0;">${route.name}${route.recommended ? ' ★' : ''}</td>
      <td style="padding:8px 12px;border-bottom:1px solid #e2e8f0;">${miles(route.distance_miles, 1)}</td>
      <td style="padding:8px 12px;border-bottom:1px solid #e2e8f0;">${duration(route.duration_seconds)}</td>
      <td style="padding:8px 12px;border-bottom:1px solid #e2e8f0;">${time(route.arrival_time)}</td>
      <td style="padding:8px 12px;border-bottom:1px solid #e2e8f0;">${average(route.average_risk)}</td>
      <td style="padding:8px 12px;border-bottom:1px solid #e2e8f0;">${miles(route.risk_miles.severe, 1)}</td>
      <td style="padding:8px 12px;border-bottom:1px solid #e2e8f0;">${miles(route.risk_miles.high, 1)}</td>
      <td style="padding:8px 12px;border-bottom:1px solid #e2e8f0;">${miles(route.risk_miles.no_travel, 1)}</td>
      <td style="padding:8px 12px;border-bottom:1px solid #e2e8f0;">${STATUS_META[route.safety_status]?.label ?? route.safety_status}</td>
    </tr>
  `).join("");

  const checkpointSection = (route) => {
    const rows = route.checkpoints.map((cp) => {
      const meta = riskMeta(cp.overall_risk);
      return `
        <tr>
          <td style="padding:4px 8px;border-bottom:1px solid #f1f5f9;">${cp.number}</td>
          <td style="padding:4px 8px;border-bottom:1px solid #f1f5f9;">${miles(cp.mile, 1)}</td>
          <td style="padding:4px 8px;border-bottom:1px solid #f1f5f9;">${time(cp.eta)}</td>
          <td style="padding:4px 8px;border-bottom:1px solid #f1f5f9;">${value(cp.wind_mph, 1, 'mph')}</td>
          <td style="padding:4px 8px;border-bottom:1px solid #f1f5f9;">${value(cp.rain_in, 2, 'in/hr')}</td>
          <td style="padding:4px 8px;border-bottom:1px solid #f1f5f9;">${value(cp.snow_in, 2, 'in/hr')}</td>
          <td style="padding:4px 8px;border-bottom:1px solid #f1f5f9;">
            <span style="background:${meta.color};color:${meta.text};padding:2px 8px;border-radius:12px;font-size:11px;font-weight:600;">${meta.label}</span>
          </td>
          <td style="padding:4px 8px;border-bottom:1px solid #f1f5f9;color:#991b1b;font-size:11px;">${cp.load_warning ?? ''}</td>
        </tr>`;
    }).join("");
    return `
      <h3 style="margin:24px 0 8px;color:#0b2233;font-size:14px;">${route.name}${route.recommended ? ' (Recommended)' : ''}</h3>
      <table style="width:100%;border-collapse:collapse;font-size:12px;">
        <thead><tr style="background:#f8fafc;text-align:left;">
          <th style="padding:6px 8px;font-weight:600;">#</th>
          <th style="padding:6px 8px;font-weight:600;">Mile</th>
          <th style="padding:6px 8px;font-weight:600;">ETA</th>
          <th style="padding:6px 8px;font-weight:600;">Wind</th>
          <th style="padding:6px 8px;font-weight:600;">Rain</th>
          <th style="padding:6px 8px;font-weight:600;">Snow</th>
          <th style="padding:6px 8px;font-weight:600;">Risk</th>
          <th style="padding:6px 8px;font-weight:600;">Load warning</th>
        </tr></thead>
        <tbody>${rows}</tbody>
      </table>`;
  };

  return `<!DOCTYPE html>
<html><head>
<meta charset="utf-8"><title>WeatherRoute Report</title>
<style>
  @media print { body { -webkit-print-color-adjust: exact; print-color-adjust: exact; } }
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; max-width: 1000px; margin: 0 auto; padding: 32px 24px; color: #1e293b; }
  @page { margin: 1cm; }
</style>
</head><body>
  <div style="display:flex;align-items:center;gap:12px;margin-bottom:24px;">
    <div>
      <h1 style="margin:0;font-size:24px;color:#0b2233;">WeatherRoute Report</h1>
      <p style="margin:4px 0 0;color:#64748b;font-size:13px;">Generated ${new Date().toLocaleString()} · Providers: ${result.providers.routing} routing, ${weatherProvider} weather</p>
    </div>
  </div>

  <div style="background:${rec.status === 'do_not_travel' ? '#fef2f2' : '#eaf6f5'};border-left:4px solid ${rec.status === 'do_not_travel' ? '#dc2626' : '#0f6b6b'};padding:16px;border-radius:8px;margin-bottom:24px;">
    <p style="margin:0 0 4px;font-size:11px;text-transform:uppercase;font-weight:700;letter-spacing:0.05em;color:${rec.status === 'do_not_travel' ? '#991b1b' : '#0f6b6b'};">
      ${rec.status === 'do_not_travel' ? 'Safety Warning' : 'Recommendation'}
    </p>
    <h2 style="margin:0;font-size:18px;color:#0b2233;">${rec.headline}</h2>
    ${rec.reasons.length ? `<ul style="margin:8px 0 0;padding-left:20px;font-size:13px;color:#475569;">${rec.reasons.map(r => `<li>${r}</li>`).join('')}</ul>` : ''}
  </div>

  <h2 style="font-size:16px;color:#0b2233;margin:0 0 12px;">Route Comparison</h2>
  <table style="width:100%;border-collapse:collapse;font-size:13px;">
    <thead><tr style="background:#f8fafc;text-align:left;">
      <th style="padding:8px 12px;font-weight:600;">Route</th>
      <th style="padding:8px 12px;font-weight:600;">Distance</th>
      <th style="padding:8px 12px;font-weight:600;">Time</th>
      <th style="padding:8px 12px;font-weight:600;">ETA</th>
      <th style="padding:8px 12px;font-weight:600;">Avg Risk</th>
      <th style="padding:8px 12px;font-weight:600;">Severe mi</th>
      <th style="padding:8px 12px;font-weight:600;">High mi</th>
      <th style="padding:8px 12px;font-weight:600;">No Travel mi</th>
      <th style="padding:8px 12px;font-weight:600;">Safety</th>
    </tr></thead>
    <tbody>${routeRows}</tbody>
  </table>

  <h2 style="font-size:16px;color:#0b2233;margin:32px 0 8px;">Checkpoint Details</h2>
  ${result.routes.map(checkpointSection).join("")}

  <div style="margin-top:32px;padding-top:16px;border-top:1px solid #e2e8f0;font-size:11px;color:#94a3b8;">
    <p>Weather data: ${weatherProvider} (${weatherUrl}). Routing: ${result.providers.routing}. Risk thresholds per WeatherRoute methodology.</p>
    <p>This report reflects conditions forecast at the time of analysis. Actual conditions may differ.</p>
  </div>
</body></html>`;
}

export default function ExportButton({ result }) {
  const handleExport = () => {
    const html = generateReport(result);
    const blob = new Blob([html], { type: "text/html" });
    const url = URL.createObjectURL(blob);
    const win = window.open(url, "_blank");
    // Give the window time to load, then trigger print dialog
    setTimeout(() => {
      win?.print();
      URL.revokeObjectURL(url);
    }, 500);
  };

  return (
    <button onClick={handleExport} className="flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-semibold text-slate-700 shadow-sm transition-all hover:bg-slate-50 hover:shadow dark:border-dark-600 dark:bg-dark-700 dark:text-slate-200 dark:hover:bg-dark-600"
      title="Export report as PDF">
      <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth="2">
        <path d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
      </svg>
      Export PDF
    </button>
  );
}
