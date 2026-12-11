import { useEffect, useRef, useState } from "react";
import { getForecast } from "../services/api";

/** Corridor forecast for a route, fetched once per route and cached. */
export function useForecast(routeId) {
  const cache = useRef(new Map());
  const [state, setState] = useState({ data: null, error: null, loading: false });

  useEffect(() => {
    if (!routeId) return setState({ data: null, error: null, loading: false });
    if (cache.current.has(routeId)) return setState({ data: cache.current.get(routeId), error: null, loading: false });
    let live = true;
    setState({ data: null, error: null, loading: true });
    getForecast(routeId)
      .then((data) => {
        cache.current.set(routeId, data);
        if (live) setState({ data, error: null, loading: false });
      })
      .catch((error) => live && setState({ data: null, error: error.message, loading: false }));
    return () => {
      live = false;
    };
  }, [routeId]);

  return state;
}
