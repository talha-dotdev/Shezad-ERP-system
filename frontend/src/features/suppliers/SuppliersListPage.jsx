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
import {
  archiveSupplier,
  blockSupplier,
  listSupplierCategories,
  listSuppliers,
  restoreSupplier,
  unblockSupplier,
} from "../../api/suppliersService.js";
import "./SuppliersListPage.css";

const PAGE_SIZE = 20;

const SORT_COLUMNS = [
  { key: "supplier_code", label: "Code" },
  { key: "company_name", label: "Company" },
  { key: "current_balance", label: "Balance" },
  { key: "created_at", label: "Added" },
];

const NUMERIC_SORT_KEYS = new Set(["current_balance"]);

const STATUS_TABS = [
  { value: "", label: "All" },
  { value: "active", label: "Active" },
  { value: "inactive", label: "Inactive" },
  { value: "blocked", label: "Blocked" },
];

const TOAST_SUCCESS_MESSAGE = {
  archive: (name) => `${name} was archived.`,
  restore: (name) => `${name} was restored.`,
  block: (name) => `${name} was blocked.`,
  unblock: (name) => `${name} was unblocked.`,
};

export default function SuppliersListPage() {
  const navigate = useNavigate();
  const { hasPermission } = useAuth();
  const { showToast } = useToast();

  const canCreate = hasPermission("supplier.create");
  const canUpdate = hasPermission("supplier.update");
  const canDelete = hasPermission("supplier.delete");
  const canBlock = hasPermission("supplier.block");
  const canViewFinancials = hasPermission("supplier.modify_financials");

  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [status, setStatus] = useState("");
  const [archivedOnly, setArchivedOnly] = useState(false);
  const [ordering, setOrdering] = useState("-created_at");
  const [page, setPage] = useState(1);

  const [data, setData] = useState({ results: [], count: 0 });
  const [categories, setCategories] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  // pendingAction: { type: 'archive' | 'restore' | 'block' | 'unblock', supplier }
  const [pendingAction, setPendingAction] = useState(null);
  const [blockReason, setBlockReason] = useState("");
  const [actionError, setActionError] = useState("");
  const [isActing, setIsActing] = useState(false);

  useEffect(() => {
    listSupplierCategories({ page_size: 100, is_active: true })
      .then((result) => setCategories(result.results || []))
      .catch(() => setCategories([])); // Non-fatal — the filter just won't have options.
  }, []);

  const fetchSuppliers = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await listSuppliers({
        search: search || undefined,
        category: category || undefined,
        status: status || undefined,
        archived: archivedOnly ? "true" : undefined,
        ordering,
        page,
        page_size: PAGE_SIZE,
      });
      // Defensive but not blind: log a clear diagnostic if the backend
      // ever returns a shape without `results` (e.g. hitting the wrong
      // endpoint) instead of silently rendering an empty list, which is
      // what made the original crash so hard to track down.
      if (!result || !Array.isArray(result.results)) {
        console.error("Unexpected suppliers API response shape:", result);
        throw new Error("Unexpected response from the server.");
      }
      setData(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load suppliers."));
      setData({ results: [], count: 0 });
    } finally {
      setIsLoading(false);
    }
  }, [search, category, status, archivedOnly, ordering, page]);

  useEffect(() => {
    const timer = setTimeout(fetchSuppliers, search ? 300 : 0);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetchSuppliers]);

  useEffect(() => {
    setPage(1);
  }, [search, category, status, archivedOnly, ordering]);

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

    // Backend requires a non-empty reason to block a supplier (it's part
    // of the audit trail — see Supplier.block()/SupplierViewSet.block).
    // This used to only be enforced server-side while the dialog's
    // placeholder said "optional but recommended", so clicking Block with
    // nothing typed always came back as a 400 with no clear indication
    // why. Now checked here first, with a message that matches reality.
    if (pendingAction.type === "block" && !blockReason.trim()) {
      setActionError("A reason is required to block a supplier.");
      return;
    }

    setIsActing(true);
    try {
      const { type, supplier } = pendingAction;
      if (type === "archive") await archiveSupplier(supplier.id);
      if (type === "restore") await restoreSupplier(supplier.id);
      if (type === "block") await blockSupplier(supplier.id, blockReason.trim());
      if (type === "unblock") await unblockSupplier(supplier.id);
      setPendingAction(null);
      setBlockReason("");
      showToast(TOAST_SUCCESS_MESSAGE[type](supplier.company_name));
      fetchSuppliers();
    } catch (err) {
      const message = getApiErrorMessage(err, "That action couldn't be completed.");
      setActionError(message);
      showToast(message, { variant: "error" });
    } finally {
      setIsActing(false);
    }
  }

  const suppliers = data.results || [];
  const hasResults = suppliers.length > 0;

  const activeFilterCount = useMemo(
    () => [category, status, archivedOnly ? "archived" : ""].filter(Boolean).length,
    [category, status, archivedOnly]
  );

  function statusBadge(supplier) {
    if (supplier.is_deleted) return <StatusBadge variant="neutral">Archived</StatusBadge>;
    if (supplier.status === "blocked") return <StatusBadge variant="danger">Blocked</StatusBadge>;
    if (supplier.status === "inactive") return <StatusBadge variant="warning">Inactive</StatusBadge>;
    return <StatusBadge variant="success">Active</StatusBadge>;
  }

  function dialogCopy() {
    if (!pendingAction) return {};
    const { type, supplier } = pendingAction;
    const name = supplier?.company_name;
    switch (type) {
      case "archive":
        return {
          title: "Archive this supplier?",
          message: `${name} will be hidden from the active list. You can restore them anytime from the Archived filter.`,
          confirmLabel: "Archive",
          tone: "danger",
        };
      case "restore":
        return {
          title: "Restore this supplier?",
          message: `${name} will reappear in the active suppliers list.`,
          confirmLabel: "Restore",
          tone: "primary",
        };
      case "block":
        return {
          title: "Block this supplier?",
          message: `${name} will not be able to be used on new purchase orders until unblocked. This action is logged.`,
          confirmLabel: "Block",
          tone: "danger",
        };
      case "unblock":
        return {
          title: "Unblock this supplier?",
          message: `${name} will be reactivated and usable on new purchase orders again.`,
          confirmLabel: "Unblock",
          tone: "primary",
        };
      default:
        return {};
    }
  }

  const dialog = dialogCopy();

  return (
    <div className="suppliers-page">
      <div className="suppliers-page__header">
        <div>
          <h1 className="suppliers-page__title">Suppliers</h1>
          <p className="suppliers-page__subtitle">
            {data.count ?? 0} supplier{data.count === 1 ? "" : "s"}
            {activeFilterCount > 0 ? " \u00b7 filtered" : ""}
            {" \u00b7 manage scrap and material suppliers, balances, and documents"}
          </p>
        </div>
        {canCreate && (
          <button type="button" className="btn btn--primary" onClick={() => navigate("/suppliers/new")}>
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
              <path d="M10 4.5v11M4.5 10h11" strokeLinecap="round" />
            </svg>
            Add Supplier
          </button>
        )}
      </div>

      <div className="suppliers-page__toolbar">
        <SearchBox placeholder="Search by name, code, contact, phone, email..." onChange={setSearch} />

        <select
          className="form-select suppliers-page__filter"
          value={category}
          onChange={(event) => setCategory(event.target.value)}
          aria-label="Filter by category"
        >
          <option value="">All categories</option>
          {categories.map((option) => (
            <option key={option.id} value={option.id}>
              {option.name}
            </option>
          ))}
        </select>

        <div className="suppliers-page__status-tabs" role="tablist" aria-label="Filter by status">
          {STATUS_TABS.map((tab) => (
            <button
              key={tab.value || "all"}
              type="button"
              role="tab"
              aria-selected={status === tab.value}
              className={`suppliers-page__status-tab${status === tab.value ? " suppliers-page__status-tab--active" : ""}`}
              onClick={() => setStatus(tab.value)}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <label className="suppliers-page__archived-toggle">
          <input
            type="checkbox"
            checked={archivedOnly}
            onChange={(event) => setArchivedOnly(event.target.checked)}
          />
          Archived only
        </label>
      </div>

      <div className="suppliers-page__table-card">
        {error && <p className="suppliers-page__error">{error}</p>}

        {!error && isLoading && (
          <div className="suppliers-page__loading">
            {Array.from({ length: 6 }).map((_, index) => (
              <div className="suppliers-page__skeleton-row" key={index} />
            ))}
          </div>
        )}

        {!error && !isLoading && !hasResults && (
          <div className="empty-state">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
              <path d="M2.5 5.5h8.3v7.4H2.5z" />
              <path d="M10.8 8.3h3.6l2.6 2.6v2h-6.2" />
              <circle cx="6" cy="15.3" r="1.6" />
              <circle cx="13.6" cy="15.3" r="1.6" />
            </svg>
            <p className="empty-state__title">
              {search || activeFilterCount > 0 ? "No matching suppliers" : "No suppliers yet"}
            </p>
            <p className="empty-state__detail">
              {search || activeFilterCount > 0
                ? "Try a different search term or clear the filters."
                : "Add your first supplier to start tracking purchases and balances."}
            </p>
            {!(search || activeFilterCount > 0) && (
              <button type="button" className="btn btn--primary empty-state__action" onClick={() => navigate("/suppliers/new")}>
                Add Supplier
              </button>
            )}
          </div>
        )}

        {!error && !isLoading && hasResults && (
          <>
            <div className="suppliers-page__table-wrap">
              <table className="suppliers-page__table">
                <thead>
                  <tr>
                    {SORT_COLUMNS.map((column) => (
                      <th key={column.key} className={NUMERIC_SORT_KEYS.has(column.key) ? "col-numeric" : undefined}>
                        <button type="button" className="suppliers-page__sort-btn" onClick={() => toggleSort(column.key)}>
                          {column.label}
                          <span className="suppliers-page__sort-icon">{sortIndicator(column.key)}</span>
                        </button>
                      </th>
                    ))}
                    <th>Contact</th>
                    <th>Phone</th>
                    <th>Category</th>
                    <th>Status</th>
                    <th className="suppliers-page__col-actions">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {suppliers.map((supplier) => (
                    <tr key={supplier.id} data-testid="supplier-row">
                      <td data-label="Code">{supplier.supplier_code}</td>
                      <td data-label="Company">
                        <Link to={`/suppliers/${supplier.id}`} className="suppliers-page__identity">
                          <span className="suppliers-page__avatar" aria-hidden="true">
                            {(supplier.company_name || "?").trim().slice(0, 2).toUpperCase()}
                          </span>
                          <span className="suppliers-page__name-link">{supplier.company_name}</span>
                        </Link>
                      </td>
                      <td data-label="Balance" className="col-numeric">
                        {canViewFinancials ? formatCurrency(supplier.current_balance) : "\u2014"}
                      </td>
                      <td data-label="Added">{formatDate(supplier.created_at)}</td>
                      <td data-label="Contact">{supplier.contact_person || "\u2014"}</td>
                      <td data-label="Phone">{supplier.mobile_primary}</td>
                      <td data-label="Category">{supplier.category_name || "\u2014"}</td>
                      <td data-label="Status">{statusBadge(supplier)}</td>
                      <td className="suppliers-page__col-actions" data-label="Actions">
                        <div className="suppliers-page__row-actions">
                          <Link to={`/suppliers/${supplier.id}`} className="btn btn--secondary btn--sm">
                            View
                          </Link>
                          {/*
                            Edit and Block/Unblock only make sense for an
                            active-or-inactive supplier — an archived
                            (soft-deleted) one should only offer View and
                            Restore until it's brought back. Previously
                            these rendered unconditionally alongside
                            Archive/Restore, so an archived row still
                            showed a working Edit link and Block button.
                          */}
                          {canUpdate && !supplier.is_deleted && (
                            <Link to={`/suppliers/${supplier.id}/edit`} className="btn btn--secondary btn--sm">
                              Edit
                            </Link>
                          )}
                          {canBlock && !supplier.is_deleted && supplier.status !== "blocked" && (
                            <button
                              type="button"
                              className="btn btn--warning btn--sm"
                              onClick={() => setPendingAction({ type: "block", supplier })}
                            >
                              Block
                            </button>
                          )}
                          {canBlock && !supplier.is_deleted && supplier.status === "blocked" && (
                            <button
                              type="button"
                              className="btn btn--secondary btn--sm"
                              onClick={() => setPendingAction({ type: "unblock", supplier })}
                            >
                              Unblock
                            </button>
                          )}
                          {canDelete && (
                            <button
                              type="button"
                              className={`btn btn--sm ${supplier.is_deleted ? "btn--secondary" : "btn--danger"}`}
                              onClick={() =>
                                setPendingAction({
                                  type: supplier.is_deleted ? "restore" : "archive",
                                  supplier,
                                })
                              }
                            >
                              {supplier.is_deleted ? "Restore" : "Archive"}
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
        message={
          pendingAction?.type === "block" ? (
            <>
              <p style={{ marginBottom: "0.6rem" }}>{dialog.message}</p>
              <textarea
                className="form-textarea"
                placeholder="Reason for blocking (required)"
                value={blockReason}
                onChange={(event) => setBlockReason(event.target.value)}
                rows={3}
                autoFocus
              />
              {actionError && <p className="suppliers-page__dialog-error">{actionError}</p>}
            </>
          ) : (
            actionError || dialog.message
          )
        }
        confirmLabel={isActing ? "Working..." : dialog.confirmLabel}
        tone={dialog.tone}
        onConfirm={handleConfirmAction}
        onCancel={() => {
          setPendingAction(null);
          setBlockReason("");
          setActionError("");
        }}
      />
    </div>
  );
}
