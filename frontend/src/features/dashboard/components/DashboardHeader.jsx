import { useState } from "react";
import { useAuth } from "../../../context/AuthContext.jsx";
import { formatDate } from "../../../utils/formatCurrency.js";
import "./DashboardHeader.css";

/**
 * Global search / notifications / theme / account menu now live in the
 * persistent app header (DashboardLayout) that wraps every page, so this
 * component no longer duplicates them here — it's just the page's own
 * title/greeting row plus a Refresh action, matching every other
 * module's PageHeader-style banner (e.g. Inventory's "Refresh" button).
 */
export default function DashboardHeader({ onRefresh, isRefreshing = false }) {
  const { user } = useAuth();
  const firstName = user?.full_name?.split(" ")[0];
  const [spinning, setSpinning] = useState(false);

  function handleRefreshClick() {
    if (!onRefresh) return;
    setSpinning(true);
    Promise.resolve(onRefresh()).finally(() => setTimeout(() => setSpinning(false), 400));
  }

  return (
    <div className="dashboard-header">
      <div className="dashboard-header__welcome">
        <h1 className="dashboard-header__greeting">Dashboard</h1>
        <p className="dashboard-header__date">
          Welcome back{firstName ? `, ${firstName}` : ""} &mdash; here&rsquo;s what&rsquo;s happening today.
        </p>
      </div>

      {onRefresh && (
        <button
          type="button"
          className="btn btn--secondary dashboard-header__refresh"
          onClick={handleRefreshClick}
          disabled={isRefreshing}
        >
          <svg
            className={spinning ? "dashboard-header__refresh-icon dashboard-header__refresh-icon--spin" : "dashboard-header__refresh-icon"}
            viewBox="0 0 20 20"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.7"
            aria-hidden="true"
          >
            <path d="M16.2 8.5A6.5 6.5 0 1 0 17 11.5" strokeLinecap="round" />
            <path d="M16.5 4.5v4.3h-4.3" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
          Refresh
        </button>
      )}
    </div>
  );
}
