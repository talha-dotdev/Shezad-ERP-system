import KpiCard from "./KpiCard.jsx";
import { kpiData } from "../data/dashboardMockData.js";
import "./KpiCardsGrid.css";

export default function KpiCardsGrid() {
  return (
    <div className="kpi-cards-grid">
      {kpiData.map((kpi) => (
        <KpiCard key={kpi.id} {...kpi} />
      ))}
    </div>
  );
}
