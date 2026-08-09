import { useAuth } from "../../context/AuthContext.jsx";
import "./RequirePermission.css";

/**
 * Phase 6 — Role Based Security.
 *
 * Blocks a route's content behind a permission-code check (see
 * AuthContext.hasPermission), showing a friendly "you don't have access"
 * panel instead of rendering a page that would just fail its API calls
 * with 403s. This is a UX layer only — the real enforcement is always
 * the backend's HasPermissionCode/RequiresStepUp permission classes;
 * this component exists so the person gets a clear, immediate explanation
 * rather than a blank or broken-looking page.
 *
 * Usage: <RequirePermission code="customer.view"><CustomersListPage /></RequirePermission>
 */
export default function RequirePermission({ code, children }) {
  const { hasPermission } = useAuth();

  if (!code || hasPermission(code)) {
    return children;
  }

  return (
    <div className="access-denied">
      <div className="access-denied__icon" aria-hidden="true">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6">
          <circle cx="12" cy="12" r="9.2" />
          <path d="M8.3 8.3l7.4 7.4M15.7 8.3l-7.4 7.4" strokeLinecap="round" />
        </svg>
      </div>
      <h2 className="access-denied__title">You don&apos;t have access to this section</h2>
      <p className="access-denied__detail">
        Your account doesn&apos;t have the permissions needed to view this page. If you
        believe this is a mistake, ask an Owner or Manager to review your role.
      </p>
    </div>
  );
}
