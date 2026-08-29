import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import DetailSkeleton from "../../components/common/DetailSkeleton.jsx";
import ConfirmDialog from "../../components/common/ConfirmDialog.jsx";
import { formatCurrency, formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { useToast } from "../../context/ToastContext.jsx";
import { archiveItem, createStock, getItem, listStockMovements, restoreItem } from "../../api/inventoryService.js";
import { listWarehouses } from "../../api/coreService.js";
import InventoryTabs from "./InventoryTabs.jsx";
import "./ItemDetailPage.css";

const STOCK_STATUS_BADGE = {
  in_stock: { variant: "success", label: "In Stock" },
  low_stock: { variant: "warning", label: "Low Stock" },
  out_of_stock: { variant: "danger", label: "Out of Stock" },
  over_stock: { variant: "neutral", label: "Over Stock" },
};

const MOVEMENT_BADGE = {
  RECEIPT: "success",
  ISSUE: "warning",
  ADJUSTMENT: "neutral",
  TRANSFER_IN: "success",
  TRANSFER_OUT: "warning",
  RETURN: "neutral",
};

export default function ItemDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { hasPermission } = useAuth();
  const { showToast } = useToast();
  const canUpdate = hasPermission("inventory.update");
  const canDelete = hasPermission("inventory.delete");
  const canManageStock = hasPermission("inventory.manage");

  const [item, setItem] = useState(null);
  const [movements, setMovements] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isLoadingMovements, setIsLoadingMovements] = useState(true);
  const [error, setError] = useState("");

  const [archiveDialogOpen, setArchiveDialogOpen] = useState(false);
  const [archiveError, setArchiveError] = useState("");
  const [isArchiving, setIsArchiving] = useState(false);

  // "Add to warehouse" — creates a zero-quantity Stock row for a
  // warehouse this item doesn't have one at yet. Actual quantity is
  // then set via Receive on the Stock page, same as any other stock
  // change (see apps/inventory/models.py Stock docstring — quantity is
  // never writable directly).
  const [warehouses, setWarehouses] = useState([]);
  const [addWarehouseOpen, setAddWarehouseOpen] = useState(false);
  const [selectedWarehouse, setSelectedWarehouse] = useState("");
  const [addWarehouseError, setAddWarehouseError] = useState("");
  const [isAddingWarehouse, setIsAddingWarehouse] = useState(false);

  const loadItem = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await getItem(id);
      setItem(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load this item."));
    } finally {
      setIsLoading(false);
    }
  }, [id]);

  const loadMovements = useCallback(async () => {
    setIsLoadingMovements(true);
    try {
      const result = await listStockMovements({ item: id, ordering: "-created_at", page_size: 10 });
      setMovements(result?.results || []);
    } catch (err) {
      console.error("Couldn't load recent movements for this item:", err);
      setMovements([]);
    } finally {
      setIsLoadingMovements(false);
    }
  }, [id]);

  useEffect(() => {
    loadItem();
    loadMovements();
  }, [loadItem, loadMovements]);

  useEffect(() => {
    listWarehouses({ page_size: 100 })
      .then((result) => setWarehouses(result?.results || []))
      .catch(() => setWarehouses([]));
  }, []);

  async function handleArchiveConfirm() {
    setArchiveError("");
    setIsArchiving(true);
    try {
      if (item.is_deleted) {
        await restoreItem(item.id);
        showToast(`${item.name} was restored.`);
      } else {
        await archiveItem(item.id);
        showToast(`${item.name} was archived.`);
      }
      setArchiveDialogOpen(false);
      loadItem();
    } catch (err) {
      setArchiveError(getApiErrorMessage(err, "That action couldn't be completed."));
    } finally {
      setIsArchiving(false);
    }
  }

  const stockedWarehouseIds = new Set((item?.stock_by_warehouse || []).map((row) => row.warehouse));
  const availableWarehouses = warehouses.filter((wh) => !stockedWarehouseIds.has(wh.id));

  async function handleAddWarehouse() {
    if (!selectedWarehouse) {
      setAddWarehouseError("Choose a warehouse.");
      return;
    }
    setAddWarehouseError("");
    setIsAddingWarehouse(true);
    try {
      await createStock({ item: item.id, warehouse: selectedWarehouse });
      setAddWarehouseOpen(false);
      setSelectedWarehouse("");
      showToast("Warehouse added. Use Receive on the Stock page to set opening quantity.");
      loadItem();
    } catch (err) {
      setAddWarehouseError(getApiErrorMessage(err, "Couldn't add this warehouse."));
    } finally {
      setIsAddingWarehouse(false);
    }
  }

  if (isLoading) {
    return (
      <div className="item-detail-page">
        <InventoryTabs />
        <DetailSkeleton />
      </div>
    );
  }

  if (error || !item) {
    return (
      <div className="item-detail-page">
        <InventoryTabs />
        <p className="item-detail-page__error">{error || "Item not found."}</p>
        <Link to="/inventory/items" className="btn btn--secondary">Back to Items</Link>
      </div>
    );
  }

  const stockBadgeConfig = item.is_deleted
    ? { variant: "neutral", label: "Archived" }
    : STOCK_STATUS_BADGE[item.stock_status] || STOCK_STATUS_BADGE.in_stock;

  return (
    <div className="item-detail-page">
      <InventoryTabs />

      <div className="item-detail-page__header">
        <div>
          <div className="item-detail-page__title-row">
            <h1 className="item-detail-page__title">{item.name}</h1>
            <StatusBadge variant={stockBadgeConfig.variant}>{stockBadgeConfig.label}</StatusBadge>
            {!item.is_active && <StatusBadge variant="neutral">Inactive</StatusBadge>}
          </div>
          <p className="item-detail-page__subtitle">{item.item_code}</p>
        </div>
        <div className="item-detail-page__header-actions">
          <Link to="/inventory/items" className="btn btn--secondary">Back to Items</Link>
          {canUpdate && !item.is_deleted && (
            <Link to={`/inventory/items/${item.id}/edit`} className="btn btn--secondary">Edit</Link>
          )}
          {canDelete && (
            <button
              type="button"
              className={`btn ${item.is_deleted ? "btn--secondary" : "btn--danger"}`}
              onClick={() => setArchiveDialogOpen(true)}
            >
              {item.is_deleted ? "Restore" : "Archive"}
            </button>
          )}
        </div>
      </div>

      <div className="item-detail-page__grid">
        <section className="item-detail-page__card">
          <h2 className="item-detail-page__card-title">Overview</h2>
          <dl className="item-detail-page__fact-list">
            <div><dt>Category</dt><dd>{item.category_name || "\u2014"}</dd></div>
            <div><dt>Unit</dt><dd>{item.unit}</dd></div>
            <div><dt>Barcode</dt><dd>{item.barcode || "\u2014"}</dd></div>
            <div><dt>Description</dt><dd>{item.description || "\u2014"}</dd></div>
          </dl>
        </section>

        <section className="item-detail-page__card">
          <h2 className="item-detail-page__card-title">Pricing</h2>
          <dl className="item-detail-page__fact-list">
            <div><dt>Purchase price</dt><dd>{formatCurrency(item.purchase_price)}</dd></div>
            <div><dt>Selling price</dt><dd>{formatCurrency(item.selling_price)}</dd></div>
            <div><dt>Average cost</dt><dd>{formatCurrency(item.average_cost)}</dd></div>
          </dl>
        </section>

        <section className="item-detail-page__card">
          <h2 className="item-detail-page__card-title">Metadata</h2>
          <dl className="item-detail-page__fact-list">
            <div><dt>Created by</dt><dd>{item.created_by_name || "\u2014"}</dd></div>
            <div><dt>Created</dt><dd>{formatDate(item.created_at)}</dd></div>
            <div><dt>Last updated</dt><dd>{formatDate(item.updated_at)}</dd></div>
            <div><dt>Reorder level</dt><dd>{item.reorder_level} {item.unit}</dd></div>
            <div><dt>Min / Max stock</dt><dd>{item.minimum_stock_level} / {item.maximum_stock_level ?? "\u2014"} {item.unit}</dd></div>
          </dl>
        </section>
      </div>

      <section className="item-detail-page__card item-detail-page__card--wide">
        <div className="item-detail-page__card-header">
          <h2 className="item-detail-page__card-title">Stock by Warehouse</h2>
          {canManageStock && warehouses.length > 0 && availableWarehouses.length > 0 && (
            <button type="button" className="btn btn--secondary btn--sm" onClick={() => setAddWarehouseOpen(true)}>
              + Add Warehouse
            </button>
          )}
        </div>

        {(item.stock_by_warehouse || []).length === 0 ? (
          <div className="empty-state">
            <p className="empty-state__title">Not stocked anywhere yet</p>
            {canManageStock && warehouses.length === 0 ? (
              <p className="empty-state__detail">
                No warehouses exist yet. <Link to="/inventory/warehouses">Add a warehouse</Link>, then use
                &ldquo;Add Opening Stock&rdquo; on the Stock page to set this item's starting quantity.
              </p>
            ) : (
              <p className="empty-state__detail">
                {canManageStock
                  ? "Use \u201cAdd Opening Stock\u201d on the Stock page to set this item's starting quantity."
                  : "This item has no stock records yet."}
              </p>
            )}
          </div>
        ) : (
          <div className="item-detail-page__table-wrap">
            <table className="item-detail-page__table">
              <thead>
                <tr>
                  <th>Warehouse</th>
                  <th>Quantity</th>
                  <th>Reserved</th>
                  <th>Available</th>
                  <th>Avg. Cost</th>
                  <th>Value</th>
                </tr>
              </thead>
              <tbody>
                {item.stock_by_warehouse.map((row) => (
                  <tr key={row.stock_id}>
                    <td data-label="Warehouse">{row.warehouse_name}</td>
                    <td data-label="Quantity">{row.quantity} {item.unit}</td>
                    <td data-label="Reserved">{row.reserved_quantity}</td>
                    <td data-label="Available">{row.available_quantity}</td>
                    <td data-label="Avg. Cost">{formatCurrency(row.average_cost)}</td>
                    <td data-label="Value">{formatCurrency(Number(row.quantity) * Number(row.average_cost))}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <Link to="/inventory/stock" className="item-detail-page__section-link">
          Manage stock (Receive / Issue / Adjust) on the Stock page &rarr;
        </Link>
      </section>

      <section className="item-detail-page__card item-detail-page__card--wide">
        <div className="item-detail-page__card-header">
          <h2 className="item-detail-page__card-title">Recent History</h2>
        </div>

        {isLoadingMovements ? (
          <div className="item-detail-page__loading">Loading...</div>
        ) : movements.length === 0 ? (
          <div className="empty-state">
            <p className="empty-state__title">No movements yet</p>
            <p className="empty-state__detail">Receive, issue, or adjust stock to see history here.</p>
          </div>
        ) : (
          <div className="item-detail-page__table-wrap">
            <table className="item-detail-page__table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Warehouse</th>
                  <th>Type</th>
                  <th>Quantity</th>
                  <th>Before</th>
                  <th>After</th>
                  <th>User</th>
                </tr>
              </thead>
              <tbody>
                {movements.map((movement) => (
                  <tr key={movement.id}>
                    <td data-label="Date">{formatDate(movement.created_at)}</td>
                    <td data-label="Warehouse">{movement.warehouse_name}</td>
                    <td data-label="Type">
                      <StatusBadge variant={MOVEMENT_BADGE[movement.movement_type] || "neutral"}>
                        {movement.movement_type_display}
                      </StatusBadge>
                    </td>
                    <td data-label="Quantity" className={Number(movement.quantity) < 0 ? "item-detail-page__qty--negative" : "item-detail-page__qty--positive"}>
                      {Number(movement.quantity) > 0 ? "+" : ""}{movement.quantity}
                    </td>
                    <td data-label="Before">{movement.before_quantity}</td>
                    <td data-label="After">{movement.after_quantity}</td>
                    <td data-label="User">{movement.created_by_name || "\u2014"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <Link to={`/inventory/movements?item=${item.id}&item_name=${encodeURIComponent(item.name)}`} className="item-detail-page__section-link">
          View full movement history &rarr;
        </Link>
      </section>

      <ConfirmDialog
        open={archiveDialogOpen}
        title={item.is_deleted ? "Restore this item?" : "Archive this item?"}
        message={
          archiveError ||
          (item.is_deleted
            ? `${item.name} will reappear in the active items list.`
            : `${item.name} will be hidden from the active list. You can restore it anytime.`)
        }
        confirmLabel={isArchiving ? "Working..." : item.is_deleted ? "Restore" : "Archive"}
        tone={item.is_deleted ? "primary" : "danger"}
        onConfirm={handleArchiveConfirm}
        onCancel={() => {
          setArchiveDialogOpen(false);
          setArchiveError("");
        }}
      />

      <ConfirmDialog
        open={addWarehouseOpen}
        title="Add this item to a warehouse"
        message={
          <div className="item-detail-page__add-warehouse-form">
            <label>
              Warehouse
              <select value={selectedWarehouse} onChange={(e) => setSelectedWarehouse(e.target.value)}>
                <option value="">Select warehouse...</option>
                {availableWarehouses.map((wh) => (
                  <option key={wh.id} value={wh.id}>{wh.name}</option>
                ))}
              </select>
            </label>
            <p className="item-detail-page__hint">
              This creates a stock record at zero quantity. Use Receive on the Stock page afterward to set the opening quantity.
            </p>
            {addWarehouseError && <p className="item-detail-page__field-error">{addWarehouseError}</p>}
          </div>
        }
        confirmLabel={isAddingWarehouse ? "Adding..." : "Add"}
        tone="primary"
        onConfirm={handleAddWarehouse}
        onCancel={() => {
          setAddWarehouseOpen(false);
          setSelectedWarehouse("");
          setAddWarehouseError("");
        }}
      />
    </div>
  );
}
