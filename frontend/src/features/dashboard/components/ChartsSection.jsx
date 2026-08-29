import ChartPlaceholder from "./ChartPlaceholder.jsx";
import TrendComparisonChart from "./TrendComparisonChart.jsx";
import InventoryItemsDonut from "./InventoryItemsDonut.jsx";
import "./ChartsSection.css";

/**
 * Integration phase: series are built by useDashboardData from the
 * Sales/Purchase Report registers (apps.reports.services) grouped by
 * day/week client-side — the same underlying rows the Reports pages
 * show in a table, just bucketed for a sparkline. Empty arrays (no
 * `reports.view` permission, or genuinely no data yet) render
 * ChartPlaceholder's existing empty state, unchanged.
 *
 * Layout: the primary Sales vs Purchases comparison sits next to the
 * Top Inventory Items donut as one wide "headline" row (matching the
 * reference dashboard's two-panel top section), with the three smaller
 * single-series trend cards as a secondary row underneath — same data
 * as before, just reorganized instead of four same-size tiles.
 */
export default function ChartsSection({ charts }) {
  const data = charts || { salesTrend: [], purchasesTrend: [], revenueTrend: [], inventoryByItem: [] };
  return (
    <section className="charts-section" aria-label="Trends">
      <h2 className="dashboard-section__title">Trends</h2>

      <div className="charts-section__headline-grid">
        <TrendComparisonChart
          title="Sales vs Purchases (7 days)"
          seriesA={data.salesTrend}
          seriesB={data.purchasesTrend}
          labelA="Sales"
          labelB="Purchases"
          accentA="var(--accent)"
          accentB="var(--primary)"
        />
        <InventoryItemsDonut data={data.inventoryByItem} />
      </div>

      <div className="charts-section__grid">
        <ChartPlaceholder title="Sales Trend (7 days)" data={data.salesTrend} type="line" accent="var(--accent)" />
        <ChartPlaceholder title="Purchases Trend (7 days)" data={data.purchasesTrend} type="line" accent="var(--primary)" />
        <ChartPlaceholder title="Revenue Trend (4 weeks)" data={data.revenueTrend} type="bar" accent="var(--success)" />
      </div>
    </section>
  );
}
