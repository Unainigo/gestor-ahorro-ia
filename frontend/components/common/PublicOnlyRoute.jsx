import { Navigate, Outlet } from "react-router-dom";

import { useAuth } from "../../hooks/useAuth.js";
import SessionLoading from "./SessionLoading.jsx";

export default function PublicOnlyRoute() {
  const { isAuthenticated, isInitializing } = useAuth();

  if (isInitializing) return <SessionLoading />;
  if (isAuthenticated) return <Navigate to="/" replace />;
  return <Outlet />;
}
