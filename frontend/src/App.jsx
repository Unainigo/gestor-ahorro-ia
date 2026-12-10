import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";

import AppLayout from "../components/common/AppLayout.jsx";
import ProtectedRoute from "../components/common/ProtectedRoute.jsx";
import PublicOnlyRoute from "../components/common/PublicOnlyRoute.jsx";
import SessionLoading from "../components/common/SessionLoading.jsx";
import Accounts from "../pages/Accounts.jsx";
import Login from "../pages/Login.jsx";
import Register from "../pages/Register.jsx";
import Transactions from "../pages/Transactions.jsx";
import { useAuth } from "../hooks/useAuth.js";

const Dashboard = lazy(() => import("../pages/Dashboard.jsx"));
const Forecast = lazy(() => import("../pages/Forecast.jsx"));
const Profile = lazy(() => import("../pages/Profile.jsx"));
const Recommendations = lazy(() => import("../pages/Recommendations.jsx"));

function LazyPage({ children }) {
  return (
    <Suspense
      fallback={
        <p className="loading-message" role="status">
          Cargando página…
        </p>
      }
    >
      {children}
    </Suspense>
  );
}

function UnknownRoute() {
  const { isAuthenticated, isInitializing } = useAuth();
  if (isInitializing) return <SessionLoading />;
  return (
    <Navigate to={isAuthenticated ? "/" : "/login"} replace />
  );
}

export default function App() {
  return (
    <Routes>
      <Route element={<PublicOnlyRoute />}>
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
      </Route>
      <Route element={<ProtectedRoute />}>
        <Route path="/" element={<AppLayout />}>
          <Route
            index
            element={
              <LazyPage>
                <Dashboard />
              </LazyPage>
            }
          />
          <Route path="accounts" element={<Accounts />} />
          <Route path="transactions" element={<Transactions />} />
          <Route path="transactions/:accountId" element={<Transactions />} />
          <Route
            path="forecast"
            element={
              <LazyPage>
                <Forecast />
              </LazyPage>
            }
          />
          <Route
            path="recommendations"
            element={
              <LazyPage>
                <Recommendations />
              </LazyPage>
            }
          />
          <Route
            path="profile"
            element={
              <LazyPage>
                <Profile />
              </LazyPage>
            }
          />
        </Route>
      </Route>
      <Route path="*" element={<UnknownRoute />} />
    </Routes>
  );
}
