import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import PurchaseTabs from "./PurchaseTabs.jsx";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import { formatCurrency, formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { getPurchaseDashboard } from "../../api/purchasesService.js";
import "./PurchaseDashboardPage.css";

const STATUS_BADGE_VARIANT = {
  DRAFT: "neutral",
  ORDERED: "warning",
  PARTIALLY_RECEIVED: "warning",
  RECEIVED: "success",
  COMPLETED: "success",
  CANCELLED: "danger",
};

function statusLabel(value) {
  return value
    .toLowerCase()
    .split("_")
    .map((word) => word[0].toUpperCase() + word.slice(1))
    .join(" ");
}

const ACCENTS = ["teal", "green", "violet", "amber"];

/**
 * Plain count/currency stat cards — deliberately NOT the shared
 * dashboard KpiCard component. KpiCard always formats its value as
 * currency and always renders a change%/trend arrow; several of these
 * numbers are counts (not money) and apps/purchases/views.py's
 * `dashboard` action does not compute a period-over-period comparison,
 * so forcing this data through KpiCard would mean either mislabelling
 * counts as currency or fabricating a trend that isn't real. Small,
 * honest, purpose-built cards instead — colored left border to match
 * the reference dashboard's visual pattern.
 */
function StatCard({ label, value, isCurrency = false, accent }) {
  return (
    <div className={`purchase-dashboard__stat-card purchase-dashboard__stat-card--${accent}`}>
      <p className="purchase-dashboard__stat-value">{isCurrency ? formatCurrency(value) : value}</p>
      <p className="purchase-dashboard__stat-label">{label}</p>
    </div>
  );
}

function PaymentStatusRow({ label, count, max, variant }) {
  const pct = max > 0 ? Math.round((count / max) * 100) : 0;
  return (
    <div className="purchase-dashboard__payment-row">
      <span className="purchase-dashboard__payment-label">{label}</span>
      <div className="purchase-dashboard__payment-bar-track">
        <div
          className={`purchase-dashboard__payment-bar purchase-dashboard__payment-bar--${variant}`}
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className="purchase-dashboard__payment-count">{count}</span>
    </div>
  );
}

export default function PurchaseDashboardPage() {
  const navigate = useNavigate();
  const { hasPermission } = useAuth();
  const canCreate = hasPermission("purchase.create");

  const [data, setData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let isMounted = true;
    setIsLoading(true);
    setError("");
    getPurchaseDashboard()
      .then((result) => {
        if (isMounted) setData(result);
      })
      .catch((err) => {
        if (isMounted) setError(getApiErrorMessage(err, "Couldn't load the purchase dashboard."));
      })
      .finally(() => {
        if (isMounted) setIsLoading(false);
      });
    return () => {
      isMounted = false;
    };
  }, []);

  const breakdown = data?.payment_status_breakdown || { unpaid: 0, partially_paid: 0, paid: 0, overdue: 0 };
  const maxBreakdown = Math.max(breakdown.unpaid, breakdown.partially_paid, breakdown.paid, breakdown.overdue, 1);
  const netPurchaseValue = data ? (Number(data.total_purchase_value) || 0) - (Number(data.total_return_value) || 0) : 0;

  return (
    <div className="purchase-dashboard">
      <PurchaseTabs />

      <div className="purchase-dashboard__header">
        <div>
          <h1 className="purchase-dashboard__title">Purchase Dashboard</h1>
          <p className="purchase-dashboard__subtitle">Purchases, receiving, and supplier payables at a glance</p>
        </div>
        {canCreate && (
          <button type="button" className="btn btn--primary" onClick={() => navigate("/purchases/new")}>
            + New Purchase
          </button>
        )}
      </div>

      {error && <p className="purchase-dashboard__error">{error}</p>}

      {isLoading && !error && (
        <div className="purchase-dashboard__stats-grid">
          {Array.from({ length: 4 }).map((_, index) => (
            <div className="purchase-dashboard__stat-skeleton" key={index} />
          ))}
        </div>
      )}

      {!isLoading && !error && data && (
        <>
          <div className="purchase-dashboard__stats-grid">
            <StatCard label="Today's Purchases" value={data.today_purchases_total} isCurrency accent={ACCENTS[0]} />
            <StatCard label="Total Purchases" value={data.total_purchases} accent={ACCENTS[0]} />
            <StatCard label="This Month's Purchases" value={data.purchases_this_month} accent={ACCENTS[1]} />
            <StatCard label="Total Purchase Value" value={data.total_purchase_value} isCurrency accent={ACCENTS[2]} />
            <StatCard label="Outstanding Supplier Payable" value={data.outstanding_supplier_payable} isCurrency accent={ACCENTS[3]} />
          </div>

          <div className="purchase-dashboard__stats-grid purchase-dashboard__stats-grid--secondary">
            <StatCard label="Pending Purchases" value={data.pending_purchases} accent={ACCENTS[0]} />
            <StatCard label="Pending Receiving" value={data.pending_receiving} accent={ACCENTS[1]} />
            <StatCard label="Purchase Returns" value={data.purchase_returns} accent={ACCENTS[2]} />
            <StatCard label="Net Purchase Value" value={netPurchaseValue} isCurrency accent={ACCENTS[3]} />
          </div>

          <div className="purchase-dashboard__stats-grid purchase-dashboard__stats-grid--secondary">
            <StatCard label="Total Return Amount" value={data.total_return_value} isCurrency accent={ACCENTS[0]} />
          </div>

          <div className="purchase-dashboard__panels">
            <div className="purchase-dashboard__card">
              <h2>Payment Status</h2>
              <PaymentStatusRow label="Unpaid" count={breakdown.unpaid} max={maxBreakdown} variant="danger" />
              <PaymentStatusRow label="Partially Paid" count={breakdown.partially_paid} max={maxBreakdown} variant="warning" />
              <PaymentStatusRow label="Paid" count={breakdown.paid} max={maxBreakdown} variant="success" />
              <PaymentStatusRow label="Overdue" count={breakdown.overdue} max={maxBreakdown} variant="danger" />
            </div>

            <div className="purchase-dashboard__card">
              <h2>Top Suppliers</h2>
              {(data.top_suppliers || []).length === 0 ? (
                <p className="purchase-dashboard__empty">No purchases yet.</p>
              ) : (
                <ul className="purchase-dashboard__rank-list">
                  {data.top_suppliers.map((supplier) => (
                    <li key={supplier.id}>
                      <span>{supplier.name}</span>
                      <strong>{formatCurrency(supplier.total)}</strong>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="purchase-dashboard__card">
              <h2>Top Purchased Items</h2>
              {(data.top_purchased_items || []).length === 0 ? (
                <p className="purchase-dashboard__empty">No purchases yet.</p>
              ) : (
                <ul className="purchase-dashboard__rank-list">
                  {data.top_purchased_items.map((item) => (
                    <li key={item.id}>
                      <span>{item.name}</span>
                      <strong>{formatCurrency(item.total)}</strong>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          <div className="purchase-dashboard__card">
            <h2>Recent Purchases</h2>
            {(data.recent_purchases || []).length === 0 ? (
              <p className="purchase-dashboard__empty">No purchases yet.</p>
            ) : (
              <div className="purchase-dashboard__table-wrap">
                <table className="purchase-dashboard__table">
                  <thead>
                    <tr><th>Purchase #</th><th>Supplier</th><th>Date</th><th>Total</th><th>Status</th></tr>
                  </thead>
                  <tbody>
                    {data.recent_purchases.map((purchase) => (
                      <tr key={purchase.id}>
                        <td><Link to={`/purchases/${purchase.id}`}>{purchase.purchase_number}</Link></td>
                        <td>{purchase.supplier_name}</td>
                        <td>{formatDate(purchase.order_date)}</td>
                        <td>{formatCurrency(purchase.grand_total)}</td>
                        <td><StatusBadge variant={STATUS_BADGE_VARIANT[purchase.status] || "neutral"}>{statusLabel(purchase.status)}</StatusBadge></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
