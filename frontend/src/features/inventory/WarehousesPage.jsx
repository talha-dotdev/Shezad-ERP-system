import { useCallback, useEffect, useState } from "react";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import ConfirmDialog from "../../components/common/ConfirmDialog.jsx";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { useToast } from "../../context/ToastContext.jsx";
import { createWarehouse, listWarehouses, updateWarehouse } from "../../api/coreService.js";
import InventoryTabs from "./InventoryTabs.jsx";
import "./WarehousesPage.css";

/**
 * Warehouses didn't previously have a frontend page at all — the backend
 * API (apps/core WarehouseViewSet) has always supported full CRUD, but
 * nothing in the UI could create one. Without at least one Warehouse,
 * Inventory's Stock records (one row per item+warehouse pair) have
 * nowhere to attach, which is why newly-created Items never appeared on
 * the Stock page. This page is intentionally minimal: list + create +
 * activate/deactivate, mirroring the "Main Warehouse" auto-created for
 * every organization (see apps/core/signals.py).
 */
export default function WarehousesPage() {
  const { user, hasPermission } = useAuth();
  const { showToast } = useToast();
  const canManage = hasPermission("inventory.manage");

  const [warehouses, setWarehouses] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const [addOpen, setAddOpen] = useState(false);
  const [form, setForm] = useState({ name: "", address: "" });
  const [addError, setAddError] = useState("");
  const [isSaving, setIsSaving] = useState(false);

  // pendingToggle: the warehouse row whose active status is being flipped
  const [pendingToggle, setPendingToggle] = useState(null);
  const [toggleError, setToggleError] = useState("");
  const [isToggling, setIsToggling] = useState(false);

  const fetchWarehouses = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await listWarehouses({ page_size: 100, ordering: "name" });
      setWarehouses(result?.results || []);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load warehouses."));
      setWarehouses([]);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchWarehouses();
  }, [fetchWarehouses]);

  async function handleAddWarehouse() {
    if (!form.name.trim()) {
      setAddError("Warehouse name is required.");
      return;
    }
    setAddError("");
    setIsSaving(true);
    try {
      await createWarehouse({
        organization: user?.organization,
        name: form.name.trim(),
        address: form.address.trim(),
      });
      setAddOpen(false);
      setForm({ name: "", address: "" });
      showToast("Warehouse added.");
      fetchWarehouses();
    } catch (err) {
      setAddError(getApiErrorMessage(err, "Couldn't create this warehouse."));
    } finally {
      setIsSaving(false);
    }
  }

  async function handleToggleConfirm() {
    if (!pendingToggle) return;
    setToggleError("");
    setIsToggling(true);
    try {
      await updateWarehouse(pendingToggle.id, { is_active: !pendingToggle.is_active });
      showToast(
        pendingToggle.is_active
          ? `${pendingToggle.name} was deactivated.`
          : `${pendingToggle.name} was activated.`
      );
      setPendingToggle(null);
      fetchWarehouses();
    } catch (err) {
      setToggleError(getApiErrorMessage(err, "That action couldn't be completed."));
    } finally {
      setIsToggling(false);
    }
  }

  const hasResults = warehouses.length > 0;

  return (
    <div className="warehouses-page">
      <InventoryTabs />
      <div className="warehouses-page__header">
        <div>
          <h1 className="warehouses-page__title">Warehouses</h1>
          <p className="warehouses-page__subtitle">
            {warehouses.length} warehouse{warehouses.length === 1 ? "" : "s"} &middot; stock is tracked per item, per warehouse
          </p>
        </div>
        {canManage && (
          <button type="button" className="btn btn--primary" onClick={() => setAddOpen(true)}>
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
              <path d="M10 4.5v11M4.5 10h11" strokeLinecap="round" />
            </svg>
            Add Warehouse
          </button>
        )}
      </div>

      <div className="warehouses-page__table-card">
        {error && <p className="warehouses-page__error">{error}</p>}

        {!error && isLoading && (
          <div className="warehouses-page__loading">
            {Array.from({ length: 3 }).map((_, index) => (
              <div className="warehouses-page__skeleton-row" key={index} />
            ))}
          </div>
        )}

        {!error && !isLoading && !hasResults && (
          <div className="empty-state">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
              <path d="M3.3 6.8h13.4M4.5 6.8v9a1 1 0 0 0 1 1h9a1 1 0 0 0 1-1v-9M8 6.8V4.5a1 1 0 0 1 1-1h2a1 1 0 0 1 1 1v2.3" />
            </svg>
            <p className="empty-state__title">No warehouses yet</p>
            <p className="empty-state__detail">
              {canManage
                ? "Add a warehouse to start recording stock for your items."
                : "No warehouse has been set up yet — ask an admin to add one."}
            </p>
          </div>
        )}

        {!error && !isLoading && hasResults && (
          <div className="warehouses-page__table-wrap">
            <table className="warehouses-page__table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Address</th>
                  <th>Main</th>
                  <th>Status</th>
                  {canManage && <th className="warehouses-page__col-actions">Actions</th>}
                </tr>
              </thead>
              <tbody>
                {warehouses.map((wh) => (
                  <tr key={wh.id}>
                    <td data-label="Name">{wh.name}</td>
                    <td data-label="Address">{wh.address || "\u2014"}</td>
                    <td data-label="Main">{wh.is_main ? <StatusBadge variant="success">Main</StatusBadge> : "\u2014"}</td>
                    <td data-label="Status">
                      <StatusBadge variant={wh.is_active ? "success" : "neutral"}>
                        {wh.is_active ? "Active" : "Inactive"}
                      </StatusBadge>
                    </td>
                    {canManage && (
                      <td className="warehouses-page__col-actions" data-label="Actions">
                        <button
                          type="button"
                          className={`btn btn--sm ${wh.is_active ? "btn--danger" : "btn--secondary"}`}
                          onClick={() => setPendingToggle(wh)}
                        >
                          {wh.is_active ? "Deactivate" : "Activate"}
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <ConfirmDialog
        open={addOpen}
        title="Add a warehouse"
        message={
          <div className="warehouses-page__form">
            <label>
              Name <span className="warehouses-page__required">*</span>
              <input
                type="text"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                placeholder="e.g. Main Warehouse, Yard 2..."
                autoFocus
              />
            </label>
            <label>
              Address (optional)
              <input
                type="text"
                value={form.address}
                onChange={(e) => setForm({ ...form, address: e.target.value })}
              />
            </label>
            {addError && <p className="warehouses-page__field-error">{addError}</p>}
          </div>
        }
        confirmLabel={isSaving ? "Saving..." : "Add"}
        tone="primary"
        onConfirm={handleAddWarehouse}
        onCancel={() => {
          setAddOpen(false);
          setAddError("");
          setForm({ name: "", address: "" });
        }}
      />

      <ConfirmDialog
        open={Boolean(pendingToggle)}
        title={pendingToggle?.is_active ? "Deactivate this warehouse?" : "Activate this warehouse?"}
        message={
          toggleError ||
          (pendingToggle?.is_active
            ? `${pendingToggle?.name} will be hidden from warehouse pickers. Existing stock records are unaffected.`
            : `${pendingToggle?.name} will become available again for stock and transfers.`)
        }
        confirmLabel={isToggling ? "Working..." : pendingToggle?.is_active ? "Deactivate" : "Activate"}
        tone={pendingToggle?.is_active ? "danger" : "primary"}
        onConfirm={handleToggleConfirm}
        onCancel={() => {
          setPendingToggle(null);
          setToggleError("");
        }}
      />
    </div>
  );
}
