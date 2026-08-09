import { formatCurrency } from "../../../utils/formatCurrency.js";
import { inventorySummary } from "../data/dashboardMockData.js";
import "./InventorySummary.css";

export default function InventorySummary() {
  return (
    <section className="inventory-summary" aria-label="Inventory summary">
      <h2 className="dashboard-section__title">Inventory Summary</h2>
      <div className="inventory-summary__grid">
        <div className="inventory-summary__tile">
          <p className="inventory-summary__value">{inventorySummary.totalMaterials}</p>
          <p className="inventory-summary__label">Total Materials</p>
        </div>
        <div className="inventory-summary__tile inventory-summary__tile--warning">
          <p className="inventory-summary__value">{inventorySummary.lowStockItems}</p>
          <p className="inventory-summary__label">Low Stock Items</p>
        </div>
        <div className="inventory-summary__tile">
          <p className="inventory-summary__value">{formatCurrency(inventorySummary.warehouseValue)}</p>
          <p className="inventory-summary__label">Warehouse Value</p>
        </div>
      </div>
    </section>
  );
}
