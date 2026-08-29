import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { formatCurrency } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { getSalesDashboard } from "../../api/salesService.js";
import SalesTabs from "./SalesTabs.jsx";
import "./SalesDashboardPage.css";

const STAT_TILES = [
  { key: "today_sales_total", label: "Today's Sales", accent: "primary", format: "currency" },
  { key: "month_sales_total", label: "This Month's Sales", accent: "accent", format: "currency" },
  { key: "total_sales_all_time", label: "Total Sales (All Time)", accent: "violet", format: "currency" },
  { key: "outstanding_balance", label: "Outstanding Balance", accent: "warning", format: "currency" },
  { key: "total_returns_count", label: "Total Returns", accent: "danger", format: "number" },
  { key: "total_returns_value", label: "Value Returned", accent: "danger", format: "currency" },
];

function statusLabel(value) {
  return (value || "").replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

export default function SalesDashboardPage() {
  const [stats, setStats] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchDashboard = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await getSalesDashboard();
      setStats(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load the sales dashboard."));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDashboard();
  }, [fetchDashboard]);

  const breakdown = stats?.payment_status_breakdown || {};
  const breakdownTotal =
    (breakdown.unpaid || 0) +
    (breakdown.partially_paid || 0) +
    (breakdown.paid || 0) +
    (breakdown.overdue || 0) +
    (breakdown.returned || 0);

  return (
    <div className="sales-dashboard">
      <SalesTabs />
      <div className="sales-dashboard__header">
        <div>
          <h1 className="sales-dashboard__title">Sales Dashboard</h1>
          <p className="sales-dashboard__subtitle">Revenue, returns, and outstanding balances at a glance</p>
        </div>
        <Link to="/sales/orders/new" className="btn btn--primary">
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
            <path d="M10 4.5v11M4.5 10h11" strokeLinecap="round" />
          </svg>
          New Sale
        </Link>
      </div>

      {error && <p className="sales-dashboard__error">{error}</p>}

      {!error && isLoading && (
        <div className="sales-dashboard__grid">
          {Array.from({ length: 6 }).map((_, index) => (
            <div className="sales-dashboard__skeleton-tile" key={index} />
          ))}
        </div>
      )}

      {!error && !isLoading && stats && (
        <>
          <div className="sales-dashboard__grid">
            {STAT_TILES.map((tile) => (
              <div className={`sales-dashboard__tile sales-dashboard__tile--${tile.accent}`} key={tile.key}>
                <p className="sales-dashboard__tile-value">
                  {tile.format === "currency" ? formatCurrency(stats[tile.key]) : stats[tile.key]}
                </p>
                <p className="sales-dashboard__tile-label">{tile.label}</p>
              </div>
            ))}
          </div>

          <div className="sales-dashboard__panels">
            <div className="sales-dashboard__panel">
              <h2 className="sales-dashboard__panel-title">Payment Status</h2>
              {breakdownTotal === 0 ? (
                <p className="sales-dashboard__empty">No confirmed sales yet.</p>
              ) : (
                <div className="sales-dashboard__bars">
                  {["unpaid", "partially_paid", "paid", "overdue", "returned"].map((key) => {
                    const count = breakdown[key] || 0;
                    const pct = breakdownTotal ? Math.round((count / breakdownTotal) * 100) : 0;
                    return (
                      <div className="sales-dashboard__bar-row" key={key}>
                        <span className="sales-dashboard__bar-label">{statusLabel(key)}</span>
                        <div className="sales-dashboard__bar-track">
                          <div
                            className={`sales-dashboard__bar-fill sales-dashboard__bar-fill--${key}`}
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                        <span className="sales-dashboard__bar-count">{count}</span>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>

            <div className="sales-dashboard__panel">
              <h2 className="sales-dashboard__panel-title">Top Customers</h2>
              {stats.top_customers.length === 0 ? (
                <p className="sales-dashboard__empty">No sales to registered customers yet.</p>
              ) : (
                <ul className="sales-dashboard__ranked-list">
                  {stats.top_customers.map((c) => (
                    <li key={c.customer_id}>
                      <span>{c.name}</span>
                      <strong>{formatCurrency(c.total)}</strong>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="sales-dashboard__panel">
              <h2 className="sales-dashboard__panel-title">Top Selling Items</h2>
              {stats.top_items.length === 0 ? (
                <p className="sales-dashboard__empty">No items sold yet.</p>
              ) : (
                <ul className="sales-dashboard__ranked-list">
                  {stats.top_items.map((i) => (
                    <li key={i.item_id}>
                      <span>{i.name}</span>
                      <strong>{formatCurrency(i.total_revenue)}</strong>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
