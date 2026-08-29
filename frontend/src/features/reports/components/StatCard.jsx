import { formatCurrency } from "../../../utils/formatCurrency.js";

/**
 * Plain stat card, same reasoning as apps.khata's own StatCard
 * (KhataDashboardPage.jsx): every figure here is real DB aggregation
 * from apps.reports.services, no fabricated trend/change% since the
 * backend doesn't compute one (module brief Section 18 — never
 * hardcode/approximate a financial figure).
 *
 * `isCount` renders the raw number instead of formatting it as
 * currency (e.g. "Number of Sales", "Employees").
 */
export default function StatCard({ label, value, accent = "primary", isCount = false }) {
  const display = isCount ? (value ?? 0).toLocaleString("en-PK") : formatCurrency(value);
  return (
    <div className={`reports-stat-card reports-stat-card--${accent}`}>
      <p className="reports-stat-card__value">{display}</p>
      <p className="reports-stat-card__label">{label}</p>
    </div>
  );
}
