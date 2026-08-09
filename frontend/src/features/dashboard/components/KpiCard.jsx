import { formatCurrency } from "../../../utils/formatCurrency.js";
import { kpiIcons } from "./kpiIcons.jsx";
import "./KpiCard.css";

/**
 * Each KPI category gets a distinct accent so the grid reads at a glance
 * (purely a CSS class choice — no data/logic implication). Falls back to
 * "primary" for any icon key not listed here.
 */
const ACCENT_BY_ICON = {
  sales: "primary",
  purchases: "accent",
  inventory: "violet",
  cash: "success",
  receivable: "success",
  payable: "warning",
  profit: "accent",
  revenue: "primary",
};

/**
 * Single KPI stat card. Purely presentational — takes a plain data object
 * (see dashboardMockData.js's kpiData shape) so swapping mock data for a
 * real API response later means no change to this component, as long as
 * the response is mapped to the same {label, value, change, trend, icon}
 * shape.
 */
export default function KpiCard({ label, value, change, trend, icon }) {
  const isUp = trend === "up";
  const isDown = trend === "down";
  const accent = ACCENT_BY_ICON[icon] || "primary";

  return (
    <div className={`kpi-card kpi-card--${accent}`}>
      <div className="kpi-card__top">
        <span className="kpi-card__icon" aria-hidden="true">
          {kpiIcons[icon]}
        </span>
        <span className={`kpi-card__change kpi-card__change--${isUp ? "up" : isDown ? "down" : "neutral"}`}>
          {(isUp || isDown) && (
            <svg viewBox="0 0 12 12" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
              {isUp ? <path d="M2 8.5 6 3.5l4 5" strokeLinecap="round" strokeLinejoin="round" /> : <path d="M2 3.5 6 8.5l4-5" strokeLinecap="round" strokeLinejoin="round" />}
            </svg>
          )}
          {Math.abs(change)}%
        </span>
      </div>
      <p className="kpi-card__value">{formatCurrency(value)}</p>
      <p className="kpi-card__label">{label}</p>
    </div>
  );
}
