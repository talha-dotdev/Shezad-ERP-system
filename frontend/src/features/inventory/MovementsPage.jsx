import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import Pagination from "../../components/common/Pagination.jsx";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import { formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { listStockMovements } from "../../api/inventoryService.js";
import InventoryTabs from "./InventoryTabs.jsx";
import "./MovementsPage.css";

const PAGE_SIZE = 25;

const MOVEMENT_TYPE_TABS = [
  { value: "", label: "All" },
  { value: "RECEIPT", label: "Receipt" },
  { value: "ISSUE", label: "Issue" },
  { value: "ADJUSTMENT", label: "Adjustment" },
  { value: "TRANSFER_IN", label: "Transfer In" },
  { value: "TRANSFER_OUT", label: "Transfer Out" },
];

const MOVEMENT_BADGE = {
  RECEIPT: "success",
  ISSUE: "warning",
  ADJUSTMENT: "neutral",
  TRANSFER_IN: "success",
  TRANSFER_OUT: "warning",
  RETURN: "neutral",
};

export default function MovementsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  // itemFilter comes from the URL (e.g. the "View full movement history"
  // link on ItemDetailPage: /inventory/movements?item={id}&item_name=...)
  // rather than local-only state, so a direct link actually pre-filters
  // the page instead of landing on the unfiltered list.
  const itemFilter = searchParams.get("item") || "";
  const itemFilterName = searchParams.get("item_name") || "";

  const [movementType, setMovementType] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [page, setPage] = useState(1);

  const [data, setData] = useState({ results: [], count: 0 });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchMovements = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await listStockMovements({
        item: itemFilter || undefined,
        movement_type: movementType || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
        ordering: "-created_at",
        page,
        page_size: PAGE_SIZE,
      });
      if (!result || !Array.isArray(result.results)) {
        console.error("Unexpected movements API response shape:", result);
        throw new Error("Unexpected response from the server.");
      }
      setData(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load stock movements."));
      setData({ results: [], count: 0 });
    } finally {
      setIsLoading(false);
    }
  }, [itemFilter, movementType, dateFrom, dateTo, page]);

  useEffect(() => {
    fetchMovements();
  }, [fetchMovements]);

  useEffect(() => {
    setPage(1);
  }, [itemFilter, movementType, dateFrom, dateTo]);

  function clearItemFilter() {
    setSearchParams((current) => {
      const next = new URLSearchParams(current);
      next.delete("item");
      next.delete("item_name");
      return next;
    });
  }

  const rows = data.results || [];
  const hasResults = rows.length > 0;

  return (
    <div className="movements-page">
      <InventoryTabs />
      <div className="movements-page__header">
        <div>
          <h1 className="movements-page__title">Stock Movements</h1>
          <p className="movements-page__subtitle">
            {data.count ?? 0} movement{data.count === 1 ? "" : "s"} \u00b7 read-only history, generated
            automatically by Receive / Issue / Adjust actions
          </p>
        </div>
      </div>

      {itemFilter && (
        <div className="movements-page__active-filter">
          Filtered by item: <strong>{itemFilterName || itemFilter}</strong>
          <button type="button" onClick={clearItemFilter}>Clear</button>
        </div>
      )}

      <div className="movements-page__toolbar">
        <div className="movements-page__type-tabs" role="tablist" aria-label="Filter by movement type">
          {MOVEMENT_TYPE_TABS.map((tab) => (
            <button
              key={tab.value || "all"}
              type="button"
              role="tab"
              aria-selected={movementType === tab.value}
              className={`movements-page__type-tab${movementType === tab.value ? " movements-page__type-tab--active" : ""}`}
              onClick={() => setMovementType(tab.value)}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div className="movements-page__date-filters">
          <label>
            From
            <input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
          </label>
          <label>
            To
            <input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
          </label>
        </div>
      </div>

      <div className="movements-page__table-card">
        {error && <p className="movements-page__error">{error}</p>}

        {!error && isLoading && (
          <div className="movements-page__loading">
            {Array.from({ length: 6 }).map((_, index) => (
              <div className="movements-page__skeleton-row" key={index} />
            ))}
          </div>
        )}

        {!error && !isLoading && !hasResults && (
          <div className="empty-state">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
              <path d="M3 5h14M3 10h14M3 15h9" strokeLinecap="round" />
            </svg>
            <p className="empty-state__title">No stock movements yet</p>
            <p className="empty-state__detail">
              Movements appear here once stock is received, issued, or adjusted from the Stock page.
            </p>
          </div>
        )}

        {!error && !isLoading && hasResults && (
          <>
            <div className="movements-page__table-wrap">
              <table className="movements-page__table">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Item</th>
                    <th>SKU</th>
                    <th>Warehouse</th>
                    <th>Type</th>
                    <th className="col-numeric">Quantity</th>
                    <th className="col-numeric">Before</th>
                    <th className="col-numeric">After</th>
                    <th>User</th>
                    <th>Reference</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((movement) => (
                    <tr key={movement.id}>
                      <td data-label="Date">{formatDate(movement.created_at)}</td>
                      <td data-label="Item">{movement.item_name}</td>
                      <td data-label="SKU">{movement.item_code}</td>
                      <td data-label="Warehouse">{movement.warehouse_name}</td>
                      <td data-label="Type">
                        <StatusBadge variant={MOVEMENT_BADGE[movement.movement_type] || "neutral"}>
                          {movement.movement_type_display}
                        </StatusBadge>
                      </td>
                      <td
                        data-label="Quantity"
                        className={`col-numeric ${Number(movement.quantity) < 0 ? "movements-page__qty--negative" : "movements-page__qty--positive"}`}
                      >
                        {Number(movement.quantity) > 0 ? "+" : ""}{movement.quantity}
                      </td>
                      <td data-label="Before" className="col-numeric">{movement.before_quantity}</td>
                      <td data-label="After" className="col-numeric">{movement.after_quantity}</td>
                      <td data-label="User">{movement.created_by_name || "\u2014"}</td>
                      <td data-label="Reference">{movement.reference || movement.reason || "\u2014"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <Pagination page={page} pageSize={PAGE_SIZE} count={data.count || 0} onPageChange={setPage} />
          </>
        )}
      </div>
    </div>
  );
}
