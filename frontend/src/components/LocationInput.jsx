import { useEffect, useId, useRef, useState } from "react";
import { geocode } from "../services/api";

/** Debounced autocomplete. value = {label, lat?, lon?}; lat/lon are set once a suggestion is picked. */
export default function LocationInput({ label, value, onChange, error, placeholder }) {
  const id = useId();
  const [options, setOptions] = useState([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const [problem, setProblem] = useState(null);
  const typed = useRef(false);
  const inputRef = useRef(null);

  useEffect(() => {
    const query = value.label.trim();
    if (!typed.current || query.length < 3 || value.lat !== undefined) {
      setOptions([]);
      return undefined;
    }
    const controller = new AbortController();
    const timer = setTimeout(() => {
      geocode(query, controller.signal)
        .then(({ results }) => {
          setOptions(results);
          setProblem(results.length ? null : "No matching places.");
          setOpen(document.activeElement === inputRef.current);
          setActive(-1);
        })
        .catch((e) => e.name !== "CanceledError" && setProblem(e.message));
    }, 350);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [value.label, value.lat]);

  const pick = (option) => {
    typed.current = false;
    onChange(option);
    setOptions([]);
    setOpen(false);
  };

  const onKeyDown = (event) => {
    if (!open || !options.length) return;
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      const step = event.key === "ArrowDown" ? 1 : -1;
      setActive((i) => (i + step + options.length) % options.length);
    } else if (event.key === "Enter" && active >= 0) {
      event.preventDefault();
      pick(options[active]);
    } else if (event.key === "Escape") setOpen(false);
  };

  return (
    <div className="relative">
      <label className="field-label" htmlFor={id}>{label}</label>
      <input
        id={id}
        ref={inputRef}
        className="field"
        autoComplete="off"
        role="combobox"
        aria-expanded={open && options.length > 0}
        aria-controls={`${id}-list`}
        aria-invalid={Boolean(error)}
        placeholder={placeholder}
        value={value.label}
        onChange={(e) => {
          typed.current = true;
          setProblem(null);
          onChange({ label: e.target.value });
        }}
        onKeyDown={onKeyDown}
        onBlur={() => setTimeout(() => setOpen(false), 150)}
        onFocus={() => setOpen(true)}
      />
      {open && options.length > 0 && (
        <ul id={`${id}-list`} role="listbox" className="absolute z-30 mt-1 max-h-64 w-full overflow-auto rounded-lg border border-slate-200 dark:border-dark-500 bg-white dark:bg-dark-700 py-1 shadow-lg">
          {options.map((option, i) => (
            <li key={`${option.label}-${option.lat}-${option.lon}`} role="option" aria-selected={i === active}>
              <button type="button" className={`block w-full px-3 py-2 text-left text-sm dark:text-slate-200 hover:bg-teal-50 dark:hover:bg-dark-600 ${i === active ? "bg-teal-50 dark:bg-dark-600" : ""}`} onMouseDown={() => pick(option)}>
                {option.label}
              </button>
            </li>
          ))}
        </ul>
      )}
      {(error || problem) && <p className="field-error">{error || problem}</p>}
    </div>
  );
}
