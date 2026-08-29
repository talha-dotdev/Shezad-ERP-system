import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import SearchBox from "../../components/common/SearchBox.jsx";
import Pagination from "../../components/common/Pagination.jsx";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import ConfirmDialog from "../../components/common/ConfirmDialog.jsx";
import { formatCurrency, formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { useToast } from "../../context/ToastContext.jsx";
import { archiveItem, listItems, restoreItem } from "../../api/inventoryService.js";
import InventoryTabs from "./InventoryTabs.jsx";
import "./ItemsListPage.css";

const PAGE_SIZE = 20;

const SORT_COLUMNS = [
  { key: "item_code", label: "Code" },
  { key: "name", label: "Name" },
  { key: "selling_price", label: "Selling Price" },
  { key: "created_at", label: "Added" },
];

const NUMERIC_SORT_KEYS = new Set(["selling_price"]);

const STOCK_STATUS_TABS = [
  { value: "", label: "All" },
  { value: "in_stock", label: "In Stock" },
  { value: "low_stock", label: "Low Stock" },
  { value: "out_of_stock", label: "Out of Stock" },
];

const STOCK_STATUS_BADGE = {
  in_stock: { variant: "success", label: "In Stock" },
  low_stock: { variant: "warning", label: "Low Stock" },
  out_of_stock: { variant: "danger", label: "Out of Stock" },
  over_stock: { variant: "neutral", label: "Over Stock" },
};

export default function ItemsListPage() {
  const navigate = useNavigate();
  const { hasPermission } = useAuth();
  const { showToast } = useToast();

  const canCreate = hasPermission("inventory.create");
  const canUpdate = hasPermission("inventory.update");
  const canDelete = hasPermission("inventory.delete");

  const [search, setSearch] = useState("");
  const [stockStatus, setStockStatus] = useState("");
  const [archivedOnly, setArchivedOnly] = useState(false);
  const [ordering, setOrdering] = useState("-created_at");
  const [page, setPage] = useState(1);

  const [data, setData] = useState({ results: [], count: 0 });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  // pendingAction: { type: 'archive' | 'restore', item }
  const [pendingAction, setPendingAction] = useState(null);
  const [actionError, setActionError] = useState("");
  const [isActing, setIsActing] = useState(false);

  const fetchItems = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await listItems({
        search: search || undefined,
        stock_status: stockStatus || undefined,
        archived: archivedOnly ? "true" : undefined,
        ordering,
        page,
        page_size: PAGE_SIZE,
      });
      if (!result || !Array.isArray(result.results)) {
        console.error("Unexpected items API response shape:", result);
        throw new Error("Unexpected response from the server.");
      }
      setData(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load items."));
      setData({ results: [], count: 0 });
    } finally {
      setIsLoading(false);
    }
  }, [search, stockStatus, archivedOnly, ordering, page]);

  useEffect(() => {
    const timer = setTimeout(fetchItems, search ? 300 : 0);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetchItems]);

  useEffect(() => {
    setPage(1);
  }, [search, stockStatus, archivedOnly, ordering]);

  function toggleSort(columnKey) {
    setOrdering((current) => {
      if (current === columnKey) return `-${columnKey}`;
      if (current === `-${columnKey}`) return columnKey;
      return columnKey;
    });
  }

  function sortIndicator(columnKey) {
    if (ordering === columnKey) return "\u2191";
    if (ordering === `-${columnKey}`) return "\u2193";
    return "";
  }

  async function handleConfirmAction() {
    if (!pendingAction) return;
    setActionError("");
    setIsActing(true);
    try {
      const { type, item } = pendingAction;
      if (type === "archive") await archiveItem(item.id);
      if (type === "restore") await restoreItem(item.id);
      setPendingAction(null);
      showToast(type === "archive" ? `${item.name} was archived.` : `${item.name} was restored.`);
      fetchItems();
    } catch (err) {
      const message = getApiErrorMessage(err, "That action couldn't be completed.");
      setActionError(message);
      showToast(message, { variant: "error" });
    } finally {
      setIsActing(false);
    }
  }

  const items = data.results || [];
  const hasResults = items.length > 0;

  const activeFilterCount = useMemo(
    () => [stockStatus, archivedOnly ? "archived" : ""].filter(Boolean).length,
    [stockStatus, archivedOnly]
  );

  function stockBadge(item) {
    if (item.is_deleted) return <StatusBadge variant="neutral">Archived</StatusBadge>;
    const config = STOCK_STATUS_BADGE[item.stock_status] || STOCK_STATUS_BADGE.in_stock;
    return <StatusBadge variant={config.variant}>{config.label}</StatusBadge>;
  }

  function dialogCopy() {
    if (!pendingAction) return {};
    const { type, item } = pendingAction;
    const name = item?.name;
    if (type === "archive") {
      return {
        title: "Archive this item?",
        message: `${name} will be hidden from the active list. You can restore it anytime from the Archived filter.`,
        confirmLabel: "Archive",
        tone: "danger",
      };
    }
    return {
      title: "Restore this item?",
      message: `${name} will reappear in the active items list.`,
      confirmLabel: "Restore",
      tone: "primary",
    };
  }

  const dialog = dialogCopy();

  return (
    <div className="items-page">
      <InventoryTabs />
      <div className="items-page__header">
        <div>
          <h1 className="items-page__title">Items</h1>
          <p className="items-page__subtitle">
            {data.count ?? 0} item{data.count === 1 ? "" : "s"}
            {activeFilterCount > 0 ? " \u00b7 filtered" : ""}
            {" \u00b7 manage products and materials tracked in inventory"}
          </p>
        </div>
        {canCreate && (
          <button type="button" className="btn btn--primary" onClick={() => navigate("/inventory/items/new")}>
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
              <path d="M10 4.5v11M4.5 10h11" strokeLinecap="round" />
            </svg>
            Add Item
          </button>
        )}
      </div>

      <div className="items-page__toolbar">
        <SearchBox placeholder="Search by name, code, barcode..." onChange={setSearch} />

        <div className="items-page__status-tabs" role="tablist" aria-label="Filter by stock status">
          {STOCK_STATUS_TABS.map((tab) => (
            <button
              key={tab.value || "all"}
              type="button"
              role="tab"
              aria-selected={stockStatus === tab.value}
              className={`items-page__status-tab${stockStatus === tab.value ? " items-page__status-tab--active" : ""}`}
              onClick={() => setStockStatus(tab.value)}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <label className="items-page__archived-toggle">
          <input
            type="checkbox"
            checked={archivedOnly}
            onChange={(event) => setArchivedOnly(event.target.checked)}
          />
          Archived only
        </label>
      </div>

      <div className="items-page__table-card">
        {error && <p className="items-page__error">{error}</p>}

        {!error && isLoading && (
          <div className="items-page__loading">
            {Array.from({ length: 6 }).map((_, index) => (
              <div className="items-page__skeleton-row" key={index} />
            ))}
          </div>
        )}

        {!error && !isLoading && !hasResults && (
          <div className="empty-state">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
              <path d="M2.8 6.2 10 2.5l7.2 3.7L10 10z" />
              <path d="M2.8 6.2v7.6L10 17.5l7.2-3.7V6.2" />
            </svg>
            <p className="empty-state__title">
              {search || activeFilterCount > 0 ? "No matching items" : "No items yet"}
            </p>
            <p className="empty-state__detail">
              {search || activeFilterCount > 0
                ? "Try a different search term or clear the filters."
                : "Add your first item to start tracking stock."}
            </p>
            {!(search || activeFilterCount > 0) && (
              <button type="button" className="btn btn--primary empty-state__action" onClick={() => navigate("/inventory/items/new")}>
                Add Item
              </button>
            )}
          </div>
        )}

        {!error && !isLoading && hasResults && (
          <>
            <div className="items-page__table-wrap">
              <table className="items-page__table">
                <thead>
                  <tr>
                    {SORT_COLUMNS.map((column) => (
                      <th key={column.key} className={NUMERIC_SORT_KEYS.has(column.key) ? "col-numeric" : undefined}>
                        <button type="button" className="items-page__sort-btn" onClick={() => toggleSort(column.key)}>
                          {column.label}
                          <span className="items-page__sort-icon">{sortIndicator(column.key)}</span>
                        </button>
                      </th>
                    ))}
                    <th>Category</th>
                    <th>Unit</th>
                    <th className="col-numeric">Stock</th>
                    <th>Status</th>
                    <th className="items-page__col-actions">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((item) => (
                    <tr key={item.id} data-testid="item-row">
                      <td data-label="Code">{item.item_code}</td>
                      <td data-label="Name">
                        <Link to={`/inventory/items/${item.id}`} className="items-page__name-link">
                          {item.name}
                        </Link>
                      </td>
                      <td data-label="Selling Price" className="col-numeric">{formatCurrency(item.selling_price)}</td>
                      <td data-label="Added">{formatDate(item.created_at)}</td>
                      <td data-label="Category">{item.category_name || "\u2014"}</td>
                      <td data-label="Unit">{item.unit}</td>
                      <td data-label="Stock" className="col-numeric">{item.total_quantity ?? 0}</td>
                      <td data-label="Status">{stockBadge(item)}</td>
                      <td className="items-page__col-actions" data-label="Actions">
                        <div className="items-page__row-actions">
                          <Link to={`/inventory/items/${item.id}`} className="btn btn--secondary btn--sm">
                            View
                          </Link>
                          {canUpdate && !item.is_deleted && (
                            <Link to={`/inventory/items/${item.id}/edit`} className="btn btn--secondary btn--sm">
                              Edit
                            </Link>
                          )}
                          {canDelete && (
                            <button
                              type="button"
                              className={`btn btn--sm ${item.is_deleted ? "btn--secondary" : "btn--danger"}`}
                              onClick={() =>
                                setPendingAction({
                                  type: item.is_deleted ? "restore" : "archive",
                                  item,
                                })
                              }
                            >
                              {item.is_deleted ? "Restore" : "Archive"}
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <Pagination page={page} pageSize={PAGE_SIZE} count={data.count || 0} onPageChange={setPage} />
          </>
        )}
      </div>

      <ConfirmDialog
        open={Boolean(pendingAction)}
        title={dialog.title}
        message={actionError || dialog.message}
        confirmLabel={isActing ? "Working..." : dialog.confirmLabel}
        tone={dialog.tone}
        onConfirm={handleConfirmAction}
        onCancel={() => {
          setPendingAction(null);
          setActionError("");
        }}
      />
    </div>
  );
}
