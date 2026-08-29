import { useCallback, useEffect, useMemo, useState } from "react";
import Pagination from "../../components/common/Pagination.jsx";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import ConfirmDialog from "../../components/common/ConfirmDialog.jsx";
import { formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { useToast } from "../../context/ToastContext.jsx";
import { listItems } from "../../api/inventoryService.js";
import {
  cancelStockTransfer,
  completeStockTransfer,
  createStockTransfer,
  deleteStockTransfer,
  listStockTransfers,
  submitStockTransfer,
} from "../../api/inventoryService.js";
import { listWarehouses } from "../../api/coreService.js";
import InventoryTabs from "./InventoryTabs.jsx";
import "./TransfersPage.css";

const PAGE_SIZE = 20;

const STATUS_TABS = [
  { value: "", label: "All" },
  { value: "DRAFT", label: "Draft" },
  { value: "PENDING", label: "Pending" },
  { value: "COMPLETED", label: "Completed" },
  { value: "CANCELLED", label: "Cancelled" },
];

const STATUS_BADGE = {
  DRAFT: "neutral",
  PENDING: "warning",
  COMPLETED: "success",
  CANCELLED: "danger",
};

const EMPTY_FORM = { item: "", source_warehouse: "", destination_warehouse: "", quantity: "", reference: "", reason: "" };

export default function TransfersPage() {
  const { hasPermission } = useAuth();
  const { showToast } = useToast();
  const canTransfer = hasPermission("inventory.transfer");

  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);

  const [data, setData] = useState({ results: [], count: 0 });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const [items, setItems] = useState([]);
  const [warehouses, setWarehouses] = useState([]);

  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  // rowAction: { type: 'cancel'|'delete', transfer }
  const [rowAction, setRowAction] = useState(null);
  const [rowActionError, setRowActionError] = useState("");
  const [isActing, setIsActing] = useState(false);

  const fetchTransfers = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await listStockTransfers({ status: status || undefined, page, page_size: PAGE_SIZE });
      if (!result || !Array.isArray(result.results)) {
        console.error("Unexpected transfers API response shape:", result);
        throw new Error("Unexpected response from the server.");
      }
      setData(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load stock transfers."));
      setData({ results: [], count: 0 });
    } finally {
      setIsLoading(false);
    }
  }, [status, page]);

  useEffect(() => {
    fetchTransfers();
  }, [fetchTransfers]);

  useEffect(() => {
    setPage(1);
  }, [status]);

  useEffect(() => {
    // Loaded once for the create form's pickers — items/warehouses lists
    // are small in practice (this is a single-org ERP with a handful of
    // warehouses); a search-as-you-type combobox would be the right
    // upgrade if either list grows large.
    (async () => {
      try {
        const [itemsResult, warehousesResult] = await Promise.all([
          listItems({ page_size: 100 }),
          listWarehouses({ page_size: 100 }),
        ]);
        setItems(itemsResult?.results || []);
        setWarehouses(warehousesResult?.results || []);
      } catch (err) {
        console.error("Couldn't load items/warehouses for the transfer form:", err);
      }
    })();
  }, []);

  const isFormValid = useMemo(
    () => form.item && form.source_warehouse && form.destination_warehouse && form.quantity && form.source_warehouse !== form.destination_warehouse,
    [form]
  );

  async function handleCreate() {
    setFormError("");
    setIsSubmitting(true);
    try {
      await createStockTransfer(form);
      setShowCreate(false);
      setForm(EMPTY_FORM);
      showToast("Transfer created as a Draft.");
      fetchTransfers();
    } catch (err) {
      setFormError(getApiErrorMessage(err, "Couldn't create the transfer."));
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleSubmitDraft(transfer) {
    try {
      await submitStockTransfer(transfer.id);
      showToast(`Transfer for ${transfer.item_name} submitted.`);
      fetchTransfers();
    } catch (err) {
      showToast(getApiErrorMessage(err, "Couldn't submit the transfer."), { variant: "error" });
    }
  }

  async function handleComplete(transfer) {
    try {
      await completeStockTransfer(transfer.id);
      showToast(`Transfer for ${transfer.item_name} completed — stock moved.`);
      fetchTransfers();
    } catch (err) {
      showToast(getApiErrorMessage(err, "Couldn't complete the transfer."), { variant: "error" });
    }
  }

  async function handleRowActionConfirm() {
    if (!rowAction) return;
    setRowActionError("");
    setIsActing(true);
    try {
      const { type, transfer } = rowAction;
      if (type === "cancel") await cancelStockTransfer(transfer.id);
      if (type === "delete") await deleteStockTransfer(transfer.id);
      setRowAction(null);
      showToast(type === "cancel" ? "Transfer cancelled." : "Draft transfer deleted.");
      fetchTransfers();
    } catch (err) {
      setRowActionError(getApiErrorMessage(err, "That action couldn't be completed."));
    } finally {
      setIsActing(false);
    }
  }

  const rows = data.results || [];
  const hasResults = rows.length > 0;

  return (
    <div className="transfers-page">
      <InventoryTabs />
      <div className="transfers-page__header">
        <div>
          <h1 className="transfers-page__title">Stock Transfers</h1>
          <p className="transfers-page__subtitle">
            {data.count ?? 0} transfer{data.count === 1 ? "" : "s"} \u00b7 warehouse-to-warehouse movement requests
          </p>
        </div>
        {canTransfer && (
          <button type="button" className="btn btn--primary" onClick={() => setShowCreate(true)}>
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
              <path d="M10 4.5v11M4.5 10h11" strokeLinecap="round" />
            </svg>
            New Transfer
          </button>
        )}
      </div>

      <div className="transfers-page__toolbar">
        <div className="transfers-page__status-tabs" role="tablist" aria-label="Filter by status">
          {STATUS_TABS.map((tab) => (
            <button
              key={tab.value || "all"}
              type="button"
              role="tab"
              aria-selected={status === tab.value}
              className={`transfers-page__status-tab${status === tab.value ? " transfers-page__status-tab--active" : ""}`}
              onClick={() => setStatus(tab.value)}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      <div className="transfers-page__table-card">
        {error && <p className="transfers-page__error">{error}</p>}

        {!error && isLoading && (
          <div className="transfers-page__loading">
            {Array.from({ length: 6 }).map((_, index) => (
              <div className="transfers-page__skeleton-row" key={index} />
            ))}
          </div>
        )}

        {!error && !isLoading && !hasResults && (
          <div className="empty-state">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
              <path d="M3 10h9m0 0-3-3m3 3-3 3M17 6H8m0 0 3-3M8 6l3 3" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
            <p className="empty-state__title">No transfers yet</p>
            <p className="empty-state__detail">Create a transfer to move stock between warehouses.</p>
          </div>
        )}

        {!error && !isLoading && hasResults && (
          <>
            <div className="transfers-page__table-wrap">
              <table className="transfers-page__table">
                <thead>
                  <tr>
                    <th>Item</th>
                    <th>From</th>
                    <th>To</th>
                    <th className="col-numeric">Quantity</th>
                    <th>Status</th>
                    <th>Created By</th>
                    <th>Created</th>
                    <th className="transfers-page__col-actions">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((transfer) => (
                    <tr key={transfer.id}>
                      <td data-label="Item">{transfer.item_name}</td>
                      <td data-label="From">{transfer.source_warehouse_name}</td>
                      <td data-label="To">{transfer.destination_warehouse_name}</td>
                      <td data-label="Quantity" className="col-numeric">{transfer.quantity} {transfer.unit}</td>
                      <td data-label="Status">
                        <StatusBadge variant={STATUS_BADGE[transfer.status] || "neutral"}>{transfer.status}</StatusBadge>
                      </td>
                      <td data-label="Created By">{transfer.created_by_name || "\u2014"}</td>
                      <td data-label="Created">{formatDate(transfer.created_at)}</td>
                      <td className="transfers-page__col-actions" data-label="Actions">
                        {canTransfer && (
                          <div className="transfers-page__row-actions">
                            {transfer.status === "DRAFT" && (
                              <>
                                <button type="button" className="btn btn--secondary btn--sm" onClick={() => handleSubmitDraft(transfer)}>
                                  Submit
                                </button>
                                <button type="button" className="btn btn--secondary btn--sm" onClick={() => setRowAction({ type: "delete", transfer })}>
                                  Delete
                                </button>
                              </>
                            )}
                            {transfer.status === "PENDING" && (
                              <>
                                <button type="button" className="btn btn--secondary btn--sm" onClick={() => handleComplete(transfer)}>
                                  Complete
                                </button>
                                <button type="button" className="btn btn--danger btn--sm" onClick={() => setRowAction({ type: "cancel", transfer })}>
                                  Cancel
                                </button>
                              </>
                            )}
                            {transfer.status === "DRAFT" && (
                              <button type="button" className="btn btn--danger btn--sm" onClick={() => setRowAction({ type: "cancel", transfer })}>
                                Cancel
                              </button>
                            )}
                            {(transfer.status === "COMPLETED" || transfer.status === "CANCELLED") && (
                              <span className="transfers-page__no-actions">&mdash;</span>
                            )}
                          </div>
                        )}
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
        open={showCreate}
        title="New stock transfer"
        message={
          <div className="transfer-create-form">
            <label>
              Item
              <select value={form.item} onChange={(e) => setForm({ ...form, item: e.target.value })}>
                <option value="">Select item...</option>
                {items.map((item) => (
                  <option key={item.id} value={item.id}>{item.name} ({item.item_code})</option>
                ))}
              </select>
            </label>
            <label>
              Source warehouse
              <select value={form.source_warehouse} onChange={(e) => setForm({ ...form, source_warehouse: e.target.value })}>
                <option value="">Select warehouse...</option>
                {warehouses.map((wh) => (
                  <option key={wh.id} value={wh.id}>{wh.name}</option>
                ))}
              </select>
            </label>
            <label>
              Destination warehouse
              <select value={form.destination_warehouse} onChange={(e) => setForm({ ...form, destination_warehouse: e.target.value })}>
                <option value="">Select warehouse...</option>
                {warehouses.map((wh) => (
                  <option key={wh.id} value={wh.id}>{wh.name}</option>
                ))}
              </select>
            </label>
            {form.source_warehouse && form.source_warehouse === form.destination_warehouse && (
              <p className="transfer-create-form__error">Source and destination must be different.</p>
            )}
            <label>
              Quantity
              <input
                type="number"
                min="0.01"
                step="0.01"
                value={form.quantity}
                onChange={(e) => setForm({ ...form, quantity: e.target.value })}
              />
            </label>
            <label>
              Reference (optional)
              <input type="text" value={form.reference} onChange={(e) => setForm({ ...form, reference: e.target.value })} />
            </label>
            {formError && <p className="transfer-create-form__error">{formError}</p>}
          </div>
        }
        confirmLabel={isSubmitting ? "Creating..." : "Create Draft"}
        tone="primary"
        onConfirm={isFormValid ? handleCreate : undefined}
        onCancel={() => {
          setShowCreate(false);
          setForm(EMPTY_FORM);
          setFormError("");
        }}
      />

      <ConfirmDialog
        open={Boolean(rowAction)}
        title={rowAction?.type === "cancel" ? "Cancel this transfer?" : "Delete this draft?"}
        message={
          rowActionError ||
          (rowAction?.type === "cancel"
            ? "This transfer will be marked Cancelled and can no longer be completed."
            : "This draft transfer will be permanently removed.")
        }
        confirmLabel={isActing ? "Working..." : rowAction?.type === "cancel" ? "Cancel Transfer" : "Delete"}
        tone="danger"
        onConfirm={handleRowActionConfirm}
        onCancel={() => {
          setRowAction(null);
          setRowActionError("");
        }}
      />
    </div>
  );
}
