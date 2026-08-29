import { useCallback, useEffect, useState } from "react";
import SearchBox from "../../components/common/SearchBox.jsx";
import Pagination from "../../components/common/Pagination.jsx";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import ConfirmDialog from "../../components/common/ConfirmDialog.jsx";
import OwnerVerificationDialog from "../../components/security/OwnerVerificationDialog.jsx";
import useOwnerVerifiedAction from "../../hooks/useOwnerVerifiedAction.js";
import { formatCurrency } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { useToast } from "../../context/ToastContext.jsx";
import { adjustStock, addOpeningStock, issueStock, listItems, listStock, receiveStock, getInventoryOverview } from "../../api/inventoryService.js";
import { listWarehouses } from "../../api/coreService.js";
import InventoryTabs from "./InventoryTabs.jsx";
import "./StockPage.css";

const PAGE_SIZE = 20;

// Inventory Security update — must match the key registered in
// apps/accounts/sensitive_actions.py exactly.
const ADD_OPENING_STOCK_ACTION = "inventory.add_opening_stock";

/** Formats a raw numeric-ish input value to a fixed 2-decimal string,
 * exactly mirroring apps.inventory.views._opening_stock_target_id's
 * Decimal(...).quantize(Decimal("0.01")) on the backend — the Owner-OTP
 * request/verify calls and the final add_opening_stock call must all
 * agree on this exact string or the verification token won't match. */
function toFixed2(value) {
  const n = Number(value);
  return Number.isFinite(n) ? n.toFixed(2) : "0.00";
}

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

/** Local form bodies rendered inside ConfirmDialog's `message` slot — see
 * ConfirmDialog.jsx, which accepts either a string or a node there. This
 * avoids introducing a whole new modal component for three small forms. */
function ReceiveForm({ values, onChange }) {
  return (
    <div className="stock-action-form">
      <label>
        Quantity received
        <input
          type="number"
          min="0.01"
          step="0.01"
          value={values.quantity}
          onChange={(e) => onChange({ ...values, quantity: e.target.value })}
          autoFocus
        />
      </label>
      <label>
        Unit Cost <span className="stock-action-form__required">*</span>
        <input
          type="number"
          min="0"
          step="0.01"
          value={values.unit_cost}
          onChange={(e) => onChange({ ...values, unit_cost: e.target.value })}
          required
        />
      </label>
      <label>
        Reference (optional)
        <input
          type="text"
          placeholder="PO number, invoice #..."
          value={values.reference}
          onChange={(e) => onChange({ ...values, reference: e.target.value })}
        />
      </label>
    </div>
  );
}

function IssueForm({ values, onChange }) {
  return (
    <div className="stock-action-form">
      <label>
        Quantity to issue
        <input
          type="number"
          min="0.01"
          step="0.01"
          value={values.quantity}
          onChange={(e) => onChange({ ...values, quantity: e.target.value })}
          autoFocus
        />
      </label>
      <label>
        Reason
        <input
          type="text"
          placeholder="Sale, consumption, damage..."
          value={values.reason}
          onChange={(e) => onChange({ ...values, reason: e.target.value })}
        />
      </label>
    </div>
  );
}

function AdjustForm({ values, onChange, currentQuantity }) {
  return (
    <div className="stock-action-form">
      <p className="stock-action-form__hint">Current system quantity: {currentQuantity}</p>
      <label>
        Physical count
        <input
          type="number"
          min="0"
          step="0.01"
          value={values.counted_quantity}
          onChange={(e) => onChange({ ...values, counted_quantity: e.target.value })}
          autoFocus
        />
      </label>
      <label>
        Reason <span className="stock-action-form__required">*</span>
        <input
          type="text"
          placeholder="Physical count correction..."
          value={values.reason}
          onChange={(e) => onChange({ ...values, reason: e.target.value })}
        />
      </label>
    </div>
  );
}

/** "Add Opening Stock" — the single-step entry point for telling the
 * ERP an item's starting quantity (e.g. "Copper: 500 kg at Main
 * Warehouse"). Item/Warehouse are pickers rather than a free-standing
 * row action because, unlike Receive/Issue/Adjust, there may not be a
 * Stock row for this (item, warehouse) pair yet — the backend's
 * add_opening_stock action creates one if needed in the same atomic
 * operation (see apps.inventory.services.receive_stock).
 *
 * Inventory Security update: Unit Cost is now REQUIRED, not optional —
 * opening stock seeds the item's average cost from scratch, so an
 * unknown cost would corrupt valuation/COGS from day one (the backend
 * enforces this too — see OpeningStockSerializer). A live "Total
 * Inventory Value" line is shown as the entry point into this Owner-OTP-
 * protected sensitive action's confirmation, matching the numbers the
 * Owner will see referenced when their verification code arrives. */
function OpeningStockForm({ values, onChange, items, warehouses }) {
  const selectedItem = items.find((item) => item.id === values.item);
  const quantity = Number(values.quantity);
  const unitCost = Number(values.unit_cost);
  const hasTotal = values.quantity !== "" && values.unit_cost !== "" && Number.isFinite(quantity) && Number.isFinite(unitCost);
  return (
    <div className="stock-action-form">
      <label>
        Item
        <select value={values.item} onChange={(e) => onChange({ ...values, item: e.target.value })} autoFocus>
          <option value="">Select item...</option>
          {items.map((item) => (
            <option key={item.id} value={item.id}>{item.name} ({item.item_code})</option>
          ))}
        </select>
      </label>
      <label>
        Warehouse
        <select value={values.warehouse} onChange={(e) => onChange({ ...values, warehouse: e.target.value })}>
          <option value="">Select warehouse...</option>
          {warehouses.map((wh) => (
            <option key={wh.id} value={wh.id}>{wh.name}</option>
          ))}
        </select>
      </label>
      <label>
        Opening Quantity {selectedItem ? `(${selectedItem.unit})` : ""}
        <input
          type="number"
          min="0.01"
          step="0.01"
          value={values.quantity}
          onChange={(e) => onChange({ ...values, quantity: e.target.value })}
        />
      </label>
      <label>
        Unit Cost <span className="stock-action-form__required">*</span>
        <input
          type="number"
          min="0"
          step="0.01"
          value={values.unit_cost}
          onChange={(e) => onChange({ ...values, unit_cost: e.target.value })}
          required
        />
      </label>
      {hasTotal && (
        <p className="stock-action-form__hint stock-action-form__total">
          Total Inventory Value: <strong>{formatCurrency(quantity * unitCost)}</strong>
        </p>
      )}
      <p className="stock-action-form__hint">
        This is a sensitive inventory change and requires security verification from the
        account Owner before it takes effect.
      </p>
      {warehouses.length === 0 && (
        <p className="stock-action-form__hint">
          No warehouses yet — add one from the Warehouses tab first.
        </p>
      )}
    </div>
  );
}

export default function StockPage() {
  const { hasPermission } = useAuth();
  const { showToast } = useToast();
  const canAdjust = hasPermission("inventory.adjust");
  const canManage = hasPermission("inventory.manage");

  const [search, setSearch] = useState("");
  const [stockStatus, setStockStatus] = useState("");
  const [ordering, setOrdering] = useState("");
  const [page, setPage] = useState(1);

  const [data, setData] = useState({ results: [], count: 0 });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  // Same overview stats the Overview tab already fetches (getInventoryOverview) —
  // reused here for the summary strip above the table so the numbers are
  // real org-wide totals, not just whatever's on the current page.
  const [overviewStats, setOverviewStats] = useState(null);

  // dialog: { type: 'receive'|'issue'|'adjust', stock, values }
  const [dialog, setDialog] = useState(null);
  const [dialogError, setDialogError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Opening stock dialog — separate from `dialog` above since it isn't
  // tied to an existing row (it picks item + warehouse) and needs its
  // own item/warehouse option lists.
  const [openingStockOpen, setOpeningStockOpen] = useState(false);
  const [openingStockValues, setOpeningStockValues] = useState({
    item: "", warehouse: "", quantity: "", unit_cost: "",
  });
  const [openingStockError, setOpeningStockError] = useState("");
  const [isSavingOpeningStock, setIsSavingOpeningStock] = useState(false);
  const [pickerItems, setPickerItems] = useState([]);
  const [pickerWarehouses, setPickerWarehouses] = useState([]);
  const ownerVerification = useOwnerVerifiedAction();

  const fetchStock = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await listStock({
        search: search || undefined,
        stock_status: stockStatus || undefined,
        ordering: ordering || undefined,
        page,
        page_size: PAGE_SIZE,
      });
      if (!result || !Array.isArray(result.results)) {
        console.error("Unexpected stock API response shape:", result);
        throw new Error("Unexpected response from the server.");
      }
      setData(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load stock."));
      setData({ results: [], count: 0 });
    } finally {
      setIsLoading(false);
    }
  }, [search, stockStatus, ordering, page]);

  useEffect(() => {
    const timer = setTimeout(fetchStock, search ? 300 : 0);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetchStock]);

  useEffect(() => {
    getInventoryOverview().then(setOverviewStats).catch(() => setOverviewStats(null));
  }, []);

  useEffect(() => {
    setPage(1);
  }, [search, stockStatus]);

  function openOpeningStockDialog() {
    setOpeningStockError("");
    setOpeningStockValues({ item: "", warehouse: "", quantity: "", unit_cost: "" });
    setOpeningStockOpen(true);
    // Loaded on open rather than on mount — these pickers are only
    // needed here, and refetching each time keeps a newly-added Item or
    // Warehouse (from another tab) up to date without extra state wiring.
    listItems({ page_size: 200, ordering: "name" })
      .then((result) => setPickerItems(result?.results || []))
      .catch(() => setPickerItems([]));
    listWarehouses({ page_size: 100, ordering: "name", is_active: true })
      .then((result) => setPickerWarehouses(result?.results || []))
      .catch(() => setPickerWarehouses([]));
  }

  async function handleOpeningStockSubmit() {
    const { item, warehouse, quantity, unit_cost } = openingStockValues;
    if (!item || !warehouse) {
      setOpeningStockError("Choose an item and a warehouse.");
      return;
    }
    if (!quantity || Number(quantity) <= 0) {
      setOpeningStockError("Enter a quantity greater than zero.");
      return;
    }
    // Inventory Security update — Unit Cost is required, never optional
    // (the backend enforces this too — see OpeningStockSerializer).
    if (unit_cost === "" || unit_cost === null || unit_cost === undefined || Number(unit_cost) < 0) {
      setOpeningStockError("Unit cost is required when adding opening stock.");
      return;
    }
    setOpeningStockError("");
    setIsSavingOpeningStock(true);
    try {
      const itemName = pickerItems.find((i) => i.id === item)?.name || "this item";
      const warehouseName = pickerWarehouses.find((w) => w.id === warehouse)?.name || "this warehouse";
      const totalValue = formatCurrency(Number(quantity) * Number(unit_cost));
      // Inventory Security update — Owner-OTP-protected: the same
      // useOwnerVerifiedAction hook/OwnerVerificationDialog already used
      // for the User Management sensitive actions. `target_id` must be
      // built exactly the way apps.inventory.views._opening_stock_target_id
      // builds it server-side (item:warehouse:quantity:unit_cost, each
      // number fixed to 2dp) — changing quantity or unit cost after
      // requesting a code invalidates it automatically, since the string
      // no longer matches.
      const targetId = `${item}:${warehouse}:${toFixed2(quantity)}:${toFixed2(unit_cost)}`;
      await ownerVerification.run(
        ADD_OPENING_STOCK_ACTION,
        targetId,
        `add ${quantity} ${itemName} to ${warehouseName} at ${formatCurrency(Number(unit_cost))}/unit (total ${totalValue})`,
        (config) =>
          addOpeningStock(
            { item, warehouse, quantity, unit_cost, reason: "Opening stock" },
            config
          )
      );
      setOpeningStockOpen(false);
      showToast("Opening stock added successfully.");
      fetchStock();
      getInventoryOverview().then(setOverviewStats).catch(() => {});
    } catch (err) {
      setOpeningStockError(getApiErrorMessage(err, "Couldn't record opening stock."));
    } finally {
      setIsSavingOpeningStock(false);
    }
  }

  function openDialog(type, stock) {
    setDialogError("");
    if (type === "receive") setDialog({ type, stock, values: { quantity: "", unit_cost: "", reference: "" } });
    if (type === "issue") setDialog({ type, stock, values: { quantity: "", reason: "" } });
    if (type === "adjust") setDialog({ type, stock, values: { counted_quantity: stock.quantity, reason: "" } });
  }

  async function handleSubmit() {
    if (!dialog) return;
    setDialogError("");
    setIsSubmitting(true);
    try {
      const { type, stock, values } = dialog;
      if (type === "receive") {
        if (!values.quantity) throw { response: { data: { error: { message: "Quantity is required." } } } };
        // Unit Cost is required, never optional — same reasoning as
        // Add Opening Stock (see OpeningStockForm above and
        // StockReceiptSerializer.unit_cost on the backend): receive_stock
        // only recalculates Stock.average_cost when unit_cost is given,
        // so leaving it out would bump quantity while silently leaving
        // average_cost (and every valuation/COGS number built on it)
        // stale/wrong.
        if (values.unit_cost === "" || values.unit_cost === null || Number(values.unit_cost) < 0) {
          throw { response: { data: { error: { message: "Unit cost is required when receiving stock." } } } };
        }
        // Inventory Security update (per user request) — Receive is now
        // Owner-OTP-protected, the exact same pattern as Add Opening
        // Stock: target_id must match apps.inventory.views.
        // _stock_movement_target_id's format exactly (sorted field
        // names, decimals fixed to 2dp) or the backend won't recognize
        // a verified token as covering this request.
        const targetId = `${stock.id}:quantity=${toFixed2(values.quantity)}:reference=${
          values.reference || ""
        }:unit_cost=${toFixed2(values.unit_cost)}`;
        await ownerVerification.run(
          "inventory.receive_stock",
          targetId,
          `receive ${values.quantity} ${stock.item_name} into ${stock.warehouse_name} at ${formatCurrency(
            Number(values.unit_cost)
          )}/unit`,
          (config) =>
            receiveStock(
              stock.id,
              { quantity: values.quantity, unit_cost: values.unit_cost, reference: values.reference },
              config
            )
        );
      } else if (type === "issue") {
        if (!values.quantity) throw { response: { data: { error: { message: "Quantity is required." } } } };
        const targetId = `${stock.id}:quantity=${toFixed2(values.quantity)}:reference=`;
        await ownerVerification.run(
          "inventory.issue_stock",
          targetId,
          `issue ${values.quantity} ${stock.item_name} out of ${stock.warehouse_name}`,
          (config) => issueStock(stock.id, { quantity: values.quantity, reason: values.reason }, config)
        );
      } else if (type === "adjust") {
        if (!values.reason) throw { response: { data: { error: { message: "Reason is required." } } } };
        const targetId = `${stock.id}:counted_quantity=${toFixed2(
          values.counted_quantity
        )}:reason=${values.reason}`;
        await ownerVerification.run(
          "inventory.adjust_stock",
          targetId,
          `adjust ${stock.item_name} at ${stock.warehouse_name} to ${values.counted_quantity}`,
          (config) =>
            adjustStock(stock.id, { counted_quantity: values.counted_quantity, reason: values.reason }, config)
        );
      }
      setDialog(null);
      showToast("Stock updated.");
      fetchStock();
      getInventoryOverview().then(setOverviewStats).catch(() => {});
    } catch (err) {
      const message = getApiErrorMessage(err, "That action couldn't be completed.");
      setDialogError(message);
    } finally {
      setIsSubmitting(false);
    }
  }

  const items = data.results || [];
  const hasResults = items.length > 0;

  function stockBadge(row) {
    const config = STOCK_STATUS_BADGE[row.stock_status] || STOCK_STATUS_BADGE.in_stock;
    return <StatusBadge variant={config.variant}>{config.label}</StatusBadge>;
  }

  /** Fill % for the stock-health bar, derived straight from the same
   * quantity/reorder_level values already shown in the row — no new
   * calculation on the backend, just a visual read of existing numbers.
   * Capped at 100% (over-stock still reads as a full, healthy bar). */
  function stockHealthPercent(row) {
    const reorder = Number(row.reorder_level);
    const qty = Number(row.quantity);
    if (row.stock_status === "out_of_stock" || qty <= 0) return 0;
    if (!reorder || reorder <= 0) return 100;
    return Math.max(0, Math.min(100, Math.round((qty / (reorder * 2)) * 100)));
  }

  // Summary strip above the table — Total Units / Total SKUs / Low or Out
  // of Stock — pulled straight from the same getInventoryOverview() data
  // the Overview tab uses, so these are real org-wide totals rather than
  // just whatever happens to be on the current page.
  const totalUnits = overviewStats?.total_stock_quantity ?? null;
  const totalSkus = overviewStats?.total_items ?? null;
  const lowOrOutCount =
    overviewStats
      ? Number(overviewStats.low_stock_items || 0) + Number(overviewStats.out_of_stock_items || 0)
      : null;

  function dialogTitle() {
    if (!dialog) return "";
    if (dialog.type === "receive") return `Receive stock — ${dialog.stock.item_name}`;
    if (dialog.type === "issue") return `Issue stock — ${dialog.stock.item_name}`;
    return `Adjust stock — ${dialog.stock.item_name}`;
  }

  function dialogBody() {
    if (!dialog) return null;
    if (dialog.type === "receive") {
      return <ReceiveForm values={dialog.values} onChange={(values) => setDialog({ ...dialog, values })} />;
    }
    if (dialog.type === "issue") {
      return <IssueForm values={dialog.values} onChange={(values) => setDialog({ ...dialog, values })} />;
    }
    return (
      <AdjustForm
        values={dialog.values}
        onChange={(values) => setDialog({ ...dialog, values })}
        currentQuantity={dialog.stock.quantity}
      />
    );
  }

  return (
    <div className="stock-page">
      <InventoryTabs />
      <div className="stock-page__header">
        <div>
          <h1 className="stock-page__title">Stock</h1>
          <p className="stock-page__subtitle">
            {data.count ?? 0} stock record{data.count === 1 ? "" : "s"} across warehouses
          </p>
        </div>
        {canManage && (
          <button type="button" className="btn btn--primary" onClick={openOpeningStockDialog}>
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
              <path d="M10 4.5v11M4.5 10h11" strokeLinecap="round" />
            </svg>
            Add Opening Stock
          </button>
        )}
      </div>

      <div className="stock-page__stats">
        <div className="stock-page__stat">
          <span className="stock-page__stat-label">Total Units</span>
          <span className="stock-page__stat-value">{totalUnits === null ? "—" : totalUnits.toLocaleString()}</span>
        </div>
        <div className="stock-page__stat">
          <span className="stock-page__stat-label">Total SKUs</span>
          <span className="stock-page__stat-value">{totalSkus === null ? "—" : totalSkus.toLocaleString()}</span>
        </div>
        <div className="stock-page__stat stock-page__stat--warning">
          <span className="stock-page__stat-label">Low / Out of Stock</span>
          <span className="stock-page__stat-value">{lowOrOutCount === null ? "—" : lowOrOutCount.toLocaleString()}</span>
        </div>
      </div>

      <div className="stock-page__toolbar">
        <SearchBox placeholder="Search by item name or code..." onChange={setSearch} />
        <div className="stock-page__status-tabs" role="tablist" aria-label="Filter by stock status">
          {STOCK_STATUS_TABS.map((tab) => (
            <button
              key={tab.value || "all"}
              type="button"
              role="tab"
              aria-selected={stockStatus === tab.value}
              className={`stock-page__status-tab${stockStatus === tab.value ? " stock-page__status-tab--active" : ""}`}
              onClick={() => setStockStatus(tab.value)}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      <div className="stock-page__table-card">
        {error && <p className="stock-page__error">{error}</p>}

        {!error && isLoading && (
          <div className="stock-page__loading">
            {Array.from({ length: 6 }).map((_, index) => (
              <div className="stock-page__skeleton-row" key={index} />
            ))}
          </div>
        )}

        {!error && !isLoading && !hasResults && (
          <div className="empty-state">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
              <path d="M2.8 6.2 10 2.5l7.2 3.7L10 10z" />
              <path d="M2.8 6.2v7.6L10 17.5l7.2-3.7V6.2" />
            </svg>
            <p className="empty-state__title">No stock records</p>
            <p className="empty-state__detail">
              {canManage
                ? "Use \u201cAdd Opening Stock\u201d above to record how much of an item you currently have."
                : "Stock records are created once an item is stocked at a warehouse."}
            </p>
          </div>
        )}

        {!error && !isLoading && hasResults && (
          <>
            <div className="stock-page__table-wrap">
              <table className="stock-page__table">
                <thead>
                  <tr>
                    <th>Item</th>
                    <th>Category</th>
                    <th>SKU</th>
                    <th>Warehouse</th>
                    <th className="col-numeric">Quantity</th>
                    <th className="col-numeric">Reserved</th>
                    <th className="col-numeric">Available</th>
                    <th className="col-numeric">Reorder Level</th>
                    <th className="col-numeric">Value</th>
                    <th>Status</th>
                    <th>Stock Health</th>
                    <th className="stock-page__col-actions">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((row) => {
                    const health = stockHealthPercent(row);
                    return (
                    <tr key={row.id}>
                      <td data-label="Item">{row.item_name}</td>
                      <td data-label="Category">{row.category_name || "—"}</td>
                      <td data-label="SKU">{row.item_code}</td>
                      <td data-label="Warehouse">{row.warehouse_name}</td>
                      <td data-label="Quantity" className="col-numeric">{row.quantity} {row.unit}</td>
                      <td data-label="Reserved" className="col-numeric">{row.reserved_quantity}</td>
                      <td data-label="Available" className="col-numeric">{row.available_quantity}</td>
                      <td data-label="Reorder Level" className="col-numeric">{row.reorder_level ?? "—"}</td>
                      <td data-label="Value" className="col-numeric">{formatCurrency(Number(row.quantity) * Number(row.average_cost))}</td>
                      <td data-label="Status">{stockBadge(row)}</td>
                      <td data-label="Stock Health" className="stock-page__col-health">
                        <div className="stock-health-bar" role="img" aria-label={`Stock health ${health}%`}>
                          <div
                            className={`stock-health-bar__fill stock-health-bar__fill--${row.stock_status}`}
                            style={{ width: `${health}%` }}
                          />
                        </div>
                        <span className="stock-health-bar__pct">{health}%</span>
                      </td>
                      <td className="stock-page__col-actions" data-label="Actions">
                        {canAdjust ? (
                          <div className="stock-page__row-actions">
                            <button type="button" className="btn btn--secondary btn--sm" onClick={() => openDialog("receive", row)}>
                              Receive
                            </button>
                            <button type="button" className="btn btn--secondary btn--sm" onClick={() => openDialog("issue", row)}>
                              Issue
                            </button>
                            <button type="button" className="btn btn--secondary btn--sm" onClick={() => openDialog("adjust", row)}>
                              Adjust
                            </button>
                          </div>
                        ) : (
                          <span className="stock-page__no-actions">&mdash;</span>
                        )}
                      </td>
                    </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            <Pagination page={page} pageSize={PAGE_SIZE} count={data.count || 0} onPageChange={setPage} />
          </>
        )}
      </div>

      <ConfirmDialog
        open={Boolean(dialog)}
        title={dialogTitle()}
        message={
          <>
            {dialogBody()}
            {dialogError && <p className="stock-action-form__error">{dialogError}</p>}
          </>
        }
        confirmLabel={isSubmitting ? "Saving..." : "Save"}
        tone="primary"
        onConfirm={handleSubmit}
        onCancel={() => setDialog(null)}
      />

      <ConfirmDialog
        open={openingStockOpen}
        title="Confirm Inventory Change"
        message={
          <>
            <p className="stock-action-form__hint">
              Are you sure you want to make this change to inventory? This will directly change
              stock quantity and valuation.
            </p>
            <OpeningStockForm
              values={openingStockValues}
              onChange={setOpeningStockValues}
              items={pickerItems}
              warehouses={pickerWarehouses}
            />
            {openingStockError && <p className="stock-action-form__error">{openingStockError}</p>}
          </>
        }
        confirmLabel={isSavingOpeningStock ? "Saving..." : "Continue to Security Verification"}
        tone="primary"
        onConfirm={handleOpeningStockSubmit}
        onCancel={() => setOpeningStockOpen(false)}
      />

      <OwnerVerificationDialog
        open={Boolean(ownerVerification.pending)}
        action={ownerVerification.pending?.action}
        targetId={ownerVerification.pending?.targetId}
        label={ownerVerification.pending?.label}
        onVerified={ownerVerification.handleVerified}
        onCancel={ownerVerification.cancel}
      />
    </div>
  );
}
