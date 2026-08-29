import { useEffect, useState } from "react";
import KhataTabs from "./KhataTabs.jsx";
import { formatCurrency } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { getKhataDashboard } from "../../api/khataService.js";
import "./KhataDashboardPage.css";

const ACCENTS = ["teal", "green", "violet", "amber"];

/**
 * Plain stat cards — same reasoning as PurchaseDashboardPage's StatCard:
 * every figure here is real DB aggregation from
 * apps.khata.services.get_khata_dashboard_summary (module brief Section
 * 3 — "use REAL database data, never hardcode dashboard values"), no
 * fabricated trend/change% since the backend doesn't compute one.
 */
function StatCard({ label, value, accent }) {
  return (
    <div className={`khata-dashboard__stat-card khata-dashboard__stat-card--${accent}`}>
      <p className="khata-dashboard__stat-value">{formatCurrency(value)}</p>
      <p className="khata-dashboard__stat-label">{label}</p>
    </div>
  );
}

export default function KhataDashboardPage() {
  const [data, setData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let isMounted = true;
    setIsLoading(true);
    setError("");
    getKhataDashboard()
      .then((result) => {
        if (isMounted) setData(result);
      })
      .catch((err) => {
        if (isMounted) setError(getApiErrorMessage(err, "Couldn't load the Khata dashboard."));
      })
      .finally(() => {
        if (isMounted) setIsLoading(false);
      });
    return () => {
      isMounted = false;
    };
  }, []);

  return (
    <div className="khata-dashboard">
      <KhataTabs />

      <div className="khata-dashboard__header">
        <div>
          <h1 className="khata-dashboard__title">Khata Dashboard</h1>
          <p className="khata-dashboard__subtitle">Who owes us, who we owe, and today's money movement</p>
        </div>
      </div>

      {error && <p className="khata-dashboard__error">{error}</p>}

      {isLoading && !error && (
        <div className="khata-dashboard__stats-grid">
          {Array.from({ length: 4 }).map((_, index) => (
            <div className="khata-dashboard__stat-skeleton" key={index} />
          ))}
        </div>
      )}

      {!isLoading && !error && data && (
        <>
          <div className="khata-dashboard__stats-grid">
            <StatCard label="Customer Receivable" value={data.customer_receivable} accent={ACCENTS[0]} />
            <StatCard label="Supplier Payable" value={data.supplier_payable} accent={ACCENTS[1]} />
            <StatCard label="Employee Outstanding/Advances" value={data.employee_outstanding} accent={ACCENTS[2]} />
            <StatCard label="Outstanding Receivables" value={data.outstanding_receivables} accent={ACCENTS[3]} />
          </div>

          <div className="khata-dashboard__stats-grid khata-dashboard__stats-grid--secondary">
            <StatCard label="Money Lent" value={data.money_lent} accent={ACCENTS[0]} />
            <StatCard label="Money Borrowed" value={data.money_borrowed} accent={ACCENTS[1]} />
            <StatCard label="Loan Receivable" value={data.loan_receivable} accent={ACCENTS[2]} />
            <StatCard label="Loan Payable" value={data.loan_payable} accent={ACCENTS[3]} />
          </div>

          <div className="khata-dashboard__stats-grid khata-dashboard__stats-grid--secondary">
            <StatCard label="Today's Money Received" value={data.today_received} accent={ACCENTS[0]} />
            <StatCard label="Today's Money Paid" value={data.today_paid} accent={ACCENTS[1]} />
            <StatCard label="This Month's Money Received" value={data.month_received} accent={ACCENTS[2]} />
            <StatCard label="This Month's Money Paid" value={data.month_paid} accent={ACCENTS[3]} />
          </div>

          <div className="khata-dashboard__stats-grid khata-dashboard__stats-grid--secondary">
            <StatCard label="Outstanding Payables" value={data.outstanding_payables} accent={ACCENTS[0]} />
          </div>
        </>
      )}
    </div>
  );
}
