import { useCallback, useRef, useState } from "react";
import { analyzeRoutes } from "../services/api";
import { toLocalInput } from "../utils/format";

const initialForm = () => ({
  origin: { label: "" },
  destination: { label: "" },
  departure: toLocalInput(new Date(Date.now() + 3600000)),
  load: "35000",
  interval: 25,
});

/** Trip form and analysis result; lives above the router so it survives navigation. */
export function usePlanner(onSettled) {
  const [form, setForm] = useState(initialForm);
  const [result, setResult] = useState(null);
  const [selected, setSelected] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const busy = useRef(false);

  const analyze = useCallback(async (payload) => {
    if (busy.current) return;
    busy.current = true;
    setLoading(true);
    setError(null);
    try {
      const data = await analyzeRoutes(payload);
      setSelected(data.routes.find((r) => r.recommended)?.index ?? 0);
      setResult(data);
    } catch (e) {
      setError({ message: e.message, fields: e.fields });
    } finally {
      busy.current = false;
      setLoading(false);
      onSettled?.();
    }
  }, [onSettled]);

  return { form, setForm, result, selected, setSelected, loading, error, analyze };
}
