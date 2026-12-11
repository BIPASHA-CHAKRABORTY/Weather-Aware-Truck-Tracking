import { useState } from "react";
import { toLocalInput } from "../utils/format";
import { validateForm } from "../utils/validate";
import LocationInput from "./LocationInput";

const INTERVALS = [10, 25, 50];

export default function RouteForm({ form, onChange, onSubmit, loading, serverErrors }) {
  const [errors, setErrors] = useState({});
  const set = (key) => (next) => {
    onChange({ ...form, [key]: next });
    setErrors((current) => ({ ...current, [key === "load" ? "load_lb" : key]: undefined }));
  };
  const errorFor = (key) => {
    const server = serverErrors[key];
    return errors[key] || (Array.isArray(server) ? server[0] : undefined);
  };

  const submit = (event) => {
    event.preventDefault();
    const found = validateForm(form);
    setErrors(found);
    if (Object.keys(found).length) return;
    onSubmit({
      origin: form.origin,
      destination: form.destination,
      departure: new Date(form.departure).toISOString(),
      load_lb: Number(form.load),
      interval_mi: form.interval,
    });
  };

  return (
    <form onSubmit={submit} noValidate className="card space-y-4 p-4">
      <h2 className="text-sm font-bold text-navy-900">Plan a trip</h2>
      <LocationInput label="Origin" placeholder="City or address" value={form.origin} onChange={set("origin")} error={errorFor("origin")} />
      <LocationInput label="Destination" placeholder="City or address" value={form.destination} onChange={set("destination")} error={errorFor("destination")} />
      <div>
        <label className="field-label" htmlFor="departure">Departure (your local time)</label>
        <input id="departure" type="datetime-local" className="field" value={form.departure} min={toLocalInput(new Date())}
          aria-invalid={Boolean(errorFor("departure"))} onChange={(e) => set("departure")(e.target.value)} />
        {errorFor("departure") && <p className="field-error">{errorFor("departure")}</p>}
      </div>
      <div>
        <label className="field-label" htmlFor="load">Load weight (lb)</label>
        <input id="load" type="number" min="0" step="500" inputMode="numeric" className="field" value={form.load}
          aria-invalid={Boolean(errorFor("load_lb"))} onChange={(e) => set("load")(e.target.value)} />
        {errorFor("load_lb") && <p className="field-error">{errorFor("load_lb")}</p>}
      </div>
      <fieldset>
        <legend className="field-label">Weather checkpoint every</legend>
        <div className="grid grid-cols-3 gap-1 rounded-lg bg-slate-100 p-1">
          {INTERVALS.map((miles) => (
            <button key={miles} type="button" aria-pressed={form.interval === miles} onClick={() => set("interval")(miles)}
              className={`rounded-md py-1.5 text-sm font-semibold transition ${form.interval === miles ? "bg-white text-teal-700 shadow-sm" : "text-slate-500 hover:text-slate-700"}`}>
              {miles} mi
            </button>
          ))}
        </div>
      </fieldset>
      <button type="submit" disabled={loading} className="w-full rounded-lg bg-teal-700 py-2.5 text-sm font-semibold text-white transition hover:bg-teal-600 disabled:cursor-wait disabled:opacity-60">
        {loading ? "Analyzing routes…" : "Analyze Routes"}
      </button>
    </form>
  );
}
