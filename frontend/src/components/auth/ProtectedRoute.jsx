import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../../context/AuthContext.jsx";

/**
 * Phase 6 — Role Based Security (general route protection).
 *
 * Wraps any route that requires a signed-in user. Previously (Phase 1–5)
 * nothing stopped an unauthenticated visitor from navigating straight to
 * /dashboard, /customers, etc. directly by URL — the pages would just
 * fail their first API call with a 401. This closes that gap: an
 * unauthenticated visit to a protected route now redirects to /login
 * immediately, before any page content or API calls happen, and remembers
 * where they were headed via `state.from` so LoginPage could (optionally)
 * send them back after signing in.
 *
 * Usage: <ProtectedRoute><DashboardLayout>...</DashboardLayout></ProtectedRoute>
 */
export default function ProtectedRoute({ children }) {
  const { isAuthenticated } = useAuth();
  const location = useLocation();

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location }} />;
  }

  return children;
}
