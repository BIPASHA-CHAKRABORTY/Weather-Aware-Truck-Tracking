import { useCallback, useEffect, useState } from "react";
import { getStatus } from "../services/api";

export function useApiStatus() {
  const [state, setState] = useState({ phase: "checking", data: null });
  const refresh = useCallback(() => {
    getStatus()
      .then((data) => setState({ phase: "online", data }))
      .catch(() => setState({ phase: "offline", data: null }));
  }, []);
  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, 60000);
    return () => clearInterval(timer);
  }, [refresh]);
  return [state, refresh];
}
