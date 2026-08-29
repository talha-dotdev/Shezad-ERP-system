import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { formatCurrency } from "../../utils/formatCurrency.js";
import { getInventoryOverview } from "../../api/inventoryService.js";
import InventoryTabs from "./InventoryTabs.jsx";
import "./InventoryOverviewPage.css";

const STAT_TILES = [
  { key: "total_items", label: "Total Items", accent: "primary", format: "number" },
  { key: "total_stock_quantity", label: "Total Stock Quantity", accent: "accent", format: "number" },
  { key: "low_stock_items", label: "Low Stock Items", accent: "warning", format: "number" },
  { key: "out_of_stock_items", label: "Out of Stock Items", accent: "danger", format: "number" },
  { key: "total_warehouses", label: "Total Warehouses", accent: "violet", format: "number" },
  { key: "inventory_value", label: "Inventory Value", accent: "success", format: "currency" },
  { key: "todays_stock_movements", label: "Today's Stock Movements", accent: "accent", format: "number" },
];

export default function InventoryOverviewPage() {
  const [stats, setStats] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchOverview = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await getInventoryOverview();
      setStats(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load inventory overview."));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchOverview();
  }, [fetchOverview]);

  return (
    <div className="inventory-overview">
      <InventoryTabs />
      <div className="inventory-overview__header">
        <div>
          <h1 className="inventory-overview__title">Inventory</h1>
          <p className="inventory-overview__subtitle">
            Products, stock levels, and warehouse-wise availability
          </p>
        </div>
        <Link to="/inventory/items" className="btn btn--primary">
          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
            <path d="M2.8 6.2 10 2.5l7.2 3.7L10 10z" />
            <path d="M2.8 6.2v7.6L10 17.5l7.2-3.7V6.2" />
          </svg>
          View Items
        </Link>
      </div>

      {error && <p className="inventory-overview__error">{error}</p>}

      {!error && isLoading && (
        <div className="inventory-overview__grid">
          {Array.from({ length: 7 }).map((_, index) => (
            <div className="inventory-overview__skeleton-tile" key={index} />
          ))}
        </div>
      )}

      {!error && !isLoading && stats && (
        <div className="inventory-overview__grid">
          {STAT_TILES.map((tile) => (
            <div className={`inventory-overview__tile inventory-overview__tile--${tile.accent}`} key={tile.key}>
              <p className="inventory-overview__tile-value">
                {tile.format === "currency" ? formatCurrency(stats[tile.key]) : stats[tile.key]}
              </p>
              <p className="inventory-overview__tile-label">{tile.label}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
