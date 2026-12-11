import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { useApiStatus } from "./hooks/useApiStatus";
import { usePlanner } from "./hooks/usePlanner";
import { useTheme } from "./hooks/useTheme";
import AppLayout from "./layouts/AppLayout";
import DashboardPage from "./pages/DashboardPage";
import MethodologyPage from "./pages/MethodologyPage";

export default function App() {
  const [status, refreshStatus] = useApiStatus();
  const planner = usePlanner(refreshStatus);
  const theme = useTheme();
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout status={status} theme={theme} />}>
          <Route index element={<DashboardPage planner={planner} />} />
          <Route path="methodology" element={<MethodologyPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
