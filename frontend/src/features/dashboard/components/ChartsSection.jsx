import ChartPlaceholder from "./ChartPlaceholder.jsx";
import { chartsData } from "../data/dashboardMockData.js";
import "./ChartsSection.css";

export default function ChartsSection() {
  return (
    <section className="charts-section" aria-label="Trends">
      <h2 className="dashboard-section__title">Trends</h2>
      <div className="charts-section__grid">
        <ChartPlaceholder title="Sales Trend (7 days)" data={chartsData.salesTrend} type="line" accent="var(--accent)" />
        <ChartPlaceholder title="Purchases Trend (7 days)" data={chartsData.purchasesTrend} type="line" accent="var(--primary)" />
        <ChartPlaceholder title="Revenue Trend (4 weeks)" data={chartsData.revenueTrend} type="bar" accent="var(--success)" />
      </div>
    </section>
  );
}
