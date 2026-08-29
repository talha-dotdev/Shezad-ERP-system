import KpiCard from "./KpiCard.jsx";
import "./KpiCardsGrid.css";

/**
 * Integration phase: kpis now comes from useDashboardData (real
 * aggregates from Sales/Purchases/Khata/Inventory dashboards) instead
 * of the Phase-2 mock module. A kpi is simply omitted by the hook when
 * the signed-in user lacks the permission for its source module, so
 * this component doesn't need its own permission logic.
 */
export default function KpiCardsGrid({ kpis }) {
  if (!kpis || kpis.length === 0) {
    return (
      <div className="kpi-cards-grid kpi-cards-grid--empty">
        <p>No KPI data available for your role yet.</p>
      </div>
    );
  }

  return (
    <div className="kpi-cards-grid">
      {kpis.map((kpi) => (
        <KpiCard key={kpi.id} {...kpi} />
      ))}
    </div>
  );
}
