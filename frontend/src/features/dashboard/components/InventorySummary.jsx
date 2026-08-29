import { Link } from "react-router-dom";
import { formatCurrency } from "../../../utils/formatCurrency.js";
import "./InventorySummary.css";

/**
 * Integration phase: real numbers from apps.inventory's `overview`
 * action (ItemViewSet.overview) via useDashboardData — same source
 * InventoryOverviewPage.jsx itself reads, so this tile can never drift
 * from what the Inventory module shows.
 */
export default function InventorySummary({ inventorySummary }) {
  const summary = inventorySummary || { totalMaterials: 0, lowStockItems: 0, warehouseValue: 0 };
  return (
    <section className="inventory-summary" aria-label="Inventory summary">
      <div className="dashboard-section__title-row">
        <h2 className="dashboard-section__title">Inventory Summary</h2>
        <Link to="/inventory" className="dashboard-section__link">View inventory</Link>
      </div>
      <div className="inventory-summary__grid">
        <div className="inventory-summary__tile">
          <p className="inventory-summary__value">{summary.totalMaterials}</p>
          <p className="inventory-summary__label">Total Materials</p>
        </div>
        <div className="inventory-summary__tile inventory-summary__tile--warning">
          <p className="inventory-summary__value">{summary.lowStockItems}</p>
          <p className="inventory-summary__label">Low Stock Items</p>
        </div>
        <div className="inventory-summary__tile">
          <p className="inventory-summary__value">{formatCurrency(summary.warehouseValue)}</p>
          <p className="inventory-summary__label">Warehouse Value</p>
        </div>
      </div>
    </section>
  );
}
