import { useEffect, useState } from "react";
import ReportsTabs from "./ReportsTabs.jsx";
import { ReportPrintHeader, ReportPrintFooter } from "./components/ReportPrintChrome.jsx";
import ReportFilterBar from "./components/ReportFilterBar.jsx";
import StatCard from "./components/StatCard.jsx";
import ReportTable from "./components/ReportTable.jsx";
import useReportDateRange from "./hooks/useReportDateRange.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import {
  getInventoryReport, downloadInventoryReport,
  getStockMovementReport, downloadStockMovementReport,
} from "../../api/reportsService.js";
import "./ReportsShared.css";

const VALUATION_COLUMNS = [
  { key: "item_code", label: "Item Code" },
  { key: "item", label: "Item" },
  { key: "unit", label: "Unit" },
  { key: "quantity", label: "Quantity", align: "right" },
  { key: "purchase_price", label: "Purchase Price", type: "currency", align: "right" },
  { key: "selling_price", label: "Selling Price", type: "currency", align: "right" },
  { key: "value", label: "Stock Value", type: "currency", align: "right" },
];

const MOVEMENT_COLUMNS = [
  { key: "item_code", label: "Item Code" },
  { key: "item", label: "Item" },
  { key: "unit", label: "Unit" },
  { key: "opening_quantity", label: "Opening", align: "right" },
  { key: "purchased_quantity", label: "Purchased", align: "right" },
  { key: "sold_quantity", label: "Sold", align: "right" },
  { key: "returned_quantity", label: "Returned", align: "right" },
  { key: "adjusted_quantity", label: "Adjusted", align: "right" },
  { key: "transferred_quantity", label: "Transferred", align: "right" },
  { key: "closing_quantity", label: "Closing", align: "right" },
];

export default function InventoryReportPage() {
  const range = useReportDateRange("this_month");
  const [view, setView] = useState("valuation"); // "valuation" | "movement"
  const [lowStockOnly, setLowStockOnly] = useState(false);

  const [valuationData, setValuationData] = useState(null);
  const [movementData, setMovementData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let isMounted = true;
    setIsLoading(true);
    setError("");
    const loader = view === "valuation"
      ? getInventoryReport({ low_stock_only: lowStockOnly || undefined })
      : getStockMovementReport(range.params);
    loader
      .then((result) => {
        if (!isMounted) return;
        if (view === "valuation") setValuationData(result);
        else setMovementData(result);
      })
      .catch((err) => { if (isMounted) setError(getApiErrorMessage(err, "Couldn't load the Inventory Report.")); })
      .finally(() => { if (isMounted) setIsLoading(false); });
    return () => { isMounted = false; };
  }, [view, lowStockOnly, range.dateRange, range.dateFrom, range.dateTo]);

  const summary = valuationData?.summary;

  return (
    <div className="reports-page">
      <ReportsTabs />
      <ReportPrintHeader title={view === "movement" ? "Stock Movement Report" : "Inventory Report"} dateRangeLabel={view === "movement" ? range.label : "All time"} />

      <div className="reports-page__header">
        <div>
          <h1 className="reports-page__title">Inventory Report</h1>
          <p className="reports-page__subtitle">Stock valuation, low/out-of-stock items, and per-item stock movement</p>
        </div>
      </div>

      <div className="reports-filter-bar no-print">
        <div className="reports-filter-bar__group">
          <select className="form-select" value={view} onChange={(e) => setView(e.target.value)} aria-label="Inventory view">
            <option value="valuation">Stock Valuation</option>
            <option value="movement">Stock Movement</option>
          </select>
          {view === "valuation" && (
            <label style={{ display: "flex", alignItems: "center", gap: 6, fontSize: 13.5 }}>
              <input type="checkbox" checked={lowStockOnly} onChange={(e) => setLowStockOnly(e.target.checked)} />
              Low / out-of-stock only
            </label>
          )}
        </div>
      </div>

      {view === "movement" ? (
        <ReportFilterBar
          dateRange={range.dateRange}
          onDateRangeChange={range.setDateRange}
          dateFrom={range.dateFrom}
          onDateFromChange={range.setDateFrom}
          dateTo={range.dateTo}
          onDateToChange={range.setDateTo}
          onDownload={(format) => downloadStockMovementReport(range.params, format)}
        />
      ) : (
        <ReportFilterBar
          showDateRange={false}
          onDownload={(format) => downloadInventoryReport({ low_stock_only: lowStockOnly || undefined }, format)}
        />
      )}

      {error && <p className="reports-page__error">{error}</p>}
      {isLoading && !error && <div className="reports-skeleton-row" />}

      {!isLoading && !error && view === "valuation" && valuationData && (
        <>
          <div className="reports-kpi-grid">
            <StatCard label="Current Stock Quantity" value={summary.current_stock_quantity} isCount accent="primary" />
            <StatCard label="Stock Value" value={summary.stock_value} accent="success" />
            <StatCard label="Total Items" value={summary.total_items} isCount accent="accent" />
            <StatCard label="Low Stock Items" value={summary.low_stock_count} isCount accent="warning" />
            <StatCard label="Out of Stock Items" value={summary.out_of_stock_count} isCount accent="danger" />
          </div>

          {valuationData.warehouse_breakdown.length > 0 && (
            <div className="reports-section">
              <div className="reports-section__header">
                <h2 className="reports-section__title">Warehouse-wise Stock</h2>
              </div>
              <div className="reports-table-wrapper">
                <table className="reports-table">
                  <thead><tr><th>Warehouse</th><th style={{ textAlign: "right" }}>Quantity</th><th style={{ textAlign: "right" }}>Value</th></tr></thead>
                  <tbody>
                    {valuationData.warehouse_breakdown.map((row, i) => (
                      <tr key={i}><td>{row.warehouse}</td><td style={{ textAlign: "right" }}>{row.quantity}</td><td style={{ textAlign: "right" }} className="reports-table__amount">{row.value}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          <ReportTable title="Inventory Valuation" columns={VALUATION_COLUMNS} rows={valuationData.valuation} />
        </>
      )}

      {!isLoading && !error && view === "movement" && movementData && (
        <ReportTable title="Stock Movement" columns={MOVEMENT_COLUMNS} rows={movementData.rows} />
      )}
      <ReportPrintFooter />
    </div>
  );
}
