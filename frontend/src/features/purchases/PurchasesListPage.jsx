import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import SearchBox from "../../components/common/SearchBox.jsx";
import PurchaseTabs from "./PurchaseTabs.jsx";
import Pagination from "../../components/common/Pagination.jsx";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import { formatCurrency, formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { listPurchases } from "../../api/purchasesService.js";
import "./PurchasesListPage.css";

const PAGE_SIZE = 20;

const SORT_COLUMNS = [
  { key: "purchase_number", label: "Purchase #" },
  { key: "order_date", label: "Date" },
  { key: "grand_total", label: "Total" },
  { key: "due_date", label: "Due" },
];

const NUMERIC_SORT_KEYS = new Set(["grand_total"]);

const STATUS_TABS = [
  { value: "", label: "All" },
  { value: "DRAFT", label: "Draft" },
  { value: "ORDERED", label: "Ordered" },
  { value: "PARTIALLY_RECEIVED", label: "Partial" },
  { value: "RECEIVED", label: "Received" },
  { value: "COMPLETED", label: "Completed" },
  { value: "CANCELLED", label: "Cancelled" },
];

const PAYMENT_STATUS_OPTIONS = [
  { value: "", label: "All payment statuses" },
  { value: "UNPAID", label: "Unpaid" },
  { value: "PARTIALLY_PAID", label: "Partially Paid" },
  { value: "PAID", label: "Paid" },
  { value: "OVERDUE", label: "Overdue" },
];

const STATUS_BADGE_VARIANT = {
  DRAFT: "neutral",
  ORDERED: "warning",
  PARTIALLY_RECEIVED: "warning",
  RECEIVED: "success",
  COMPLETED: "success",
  CANCELLED: "danger",
};

const PAYMENT_BADGE_VARIANT = {
  UNPAID: "danger",
  PARTIALLY_PAID: "warning",
  PAID: "success",
  OVERDUE: "danger",
};

function statusLabel(value) {
  return value
    .toLowerCase()
    .split("_")
    .map((word) => word[0].toUpperCase() + word.slice(1))
    .join(" ");
}

export default function PurchasesListPage() {
  const navigate = useNavigate();
  const { hasPermission } = useAuth();

  const canCreate = hasPermission("purchase.create");

  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [paymentStatus, setPaymentStatus] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [ordering, setOrdering] = useState("-created_at");
  const [page, setPage] = useState(1);

  const [data, setData] = useState({ results: [], count: 0 });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchPurchases = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await listPurchases({
        search: search || undefined,
        status: status || undefined,
        payment_status: paymentStatus || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
        ordering,
        page,
        page_size: PAGE_SIZE,
      });
      if (!result || !Array.isArray(result.results)) {
        console.error("Unexpected purchases API response shape:", result);
        throw new Error("Unexpected response from the server.");
      }
      setData(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load purchases."));
      setData({ results: [], count: 0 });
    } finally {
      setIsLoading(false);
    }
  }, [search, status, paymentStatus, dateFrom, dateTo, ordering, page]);

  useEffect(() => {
    const timer = setTimeout(fetchPurchases, search ? 300 : 0);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetchPurchases]);

  useEffect(() => {
    setPage(1);
  }, [search, status, paymentStatus, dateFrom, dateTo, ordering]);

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

  const purchases = data.results || [];
  const hasResults = purchases.length > 0;

  const activeFilterCount = useMemo(
    () => [status, paymentStatus, dateFrom, dateTo].filter(Boolean).length,
    [status, paymentStatus, dateFrom, dateTo]
  );

  return (
    <div className="purchases-page">
      <PurchaseTabs />

      <div className="purchases-page__header">
        <div>
          <h1 className="purchases-page__title">Purchases</h1>
          <p className="purchases-page__subtitle">
            {data.count ?? 0} purchase{data.count === 1 ? "" : "s"}
            {activeFilterCount > 0 ? " \u00b7 filtered" : ""}
            {" \u00b7 purchase orders, receiving, and supplier payables"}
          </p>
        </div>
        <div className="purchases-page__header-actions">
          {canCreate && (
            <button type="button" className="btn btn--primary" onClick={() => navigate("/purchases/new")}>
              <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
                <path d="M10 4.5v11M4.5 10h11" strokeLinecap="round" />
              </svg>
              New Purchase
            </button>
          )}
        </div>
      </div>

      <div className="purchases-page__toolbar">
        <SearchBox placeholder="Search by purchase #, supplier, notes..." onChange={setSearch} />

        <select
          className="form-select purchases-page__filter"
          value={paymentStatus}
          onChange={(event) => setPaymentStatus(event.target.value)}
          aria-label="Filter by payment status"
        >
          {PAYMENT_STATUS_OPTIONS.map((option) => (
            <option key={option.value || "all"} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>

        <input
          type="date"
          className="form-input purchases-page__date"
          value={dateFrom}
          onChange={(event) => setDateFrom(event.target.value)}
          aria-label="From date"
        />
        <span className="purchases-page__date-sep">to</span>
        <input
          type="date"
          className="form-input purchases-page__date"
          value={dateTo}
          onChange={(event) => setDateTo(event.target.value)}
          aria-label="To date"
        />

        <div className="purchases-page__status-tabs" role="tablist" aria-label="Filter by status">
          {STATUS_TABS.map((tab) => (
            <button
              key={tab.value || "all"}
              type="button"
              role="tab"
              aria-selected={status === tab.value}
              className={`purchases-page__status-tab${status === tab.value ? " purchases-page__status-tab--active" : ""}`}
              onClick={() => setStatus(tab.value)}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      <div className="purchases-page__table-card">
        {error && <p className="purchases-page__error">{error}</p>}

        {!error && isLoading && (
          <div className="purchases-page__loading">
            {Array.from({ length: 6 }).map((_, index) => (
              <div className="purchases-page__skeleton-row" key={index} />
            ))}
          </div>
        )}

        {!error && !isLoading && !hasResults && (
          <div className="empty-state">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
              <path d="M3 4h2l1.3 9.2a1.6 1.6 0 0 0 1.6 1.4h6.4a1.6 1.6 0 0 0 1.6-1.3l1-6.3H6" strokeLinecap="round" strokeLinejoin="round" />
              <circle cx="8.3" cy="17" r="1.1" />
              <circle cx="14.3" cy="17" r="1.1" />
            </svg>
            <p className="empty-state__title">
              {search || activeFilterCount > 0 ? "No matching purchases" : "No purchases yet"}
            </p>
            <p className="empty-state__detail">
              {search || activeFilterCount > 0
                ? "Try a different search term or clear the filters."
                : "Create your first purchase order to start tracking receiving and payables."}
            </p>
            {!(search || activeFilterCount > 0) && (
              <button type="button" className="btn btn--primary empty-state__action" onClick={() => navigate("/purchases/new")}>
                New Purchase
              </button>
            )}
          </div>
        )}

        {!error && !isLoading && hasResults && (
          <>
            <div className="purchases-page__table-wrap">
              <table className="purchases-page__table">
                <thead>
                  <tr>
                    {SORT_COLUMNS.map((column) => (
                      <th key={column.key} className={NUMERIC_SORT_KEYS.has(column.key) ? "col-numeric" : undefined}>
                        <button type="button" className="purchases-page__sort-btn" onClick={() => toggleSort(column.key)}>
                          {column.label}
                          <span className="purchases-page__sort-icon">{sortIndicator(column.key)}</span>
                        </button>
                      </th>
                    ))}
                    <th>Supplier</th>
                    <th className="col-numeric">Paid</th>
                    <th className="col-numeric">Balance</th>
                    <th>Status</th>
                    <th>Payment</th>
                    <th className="purchases-page__col-actions">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {purchases.map((purchase) => (
                    <tr key={purchase.id} data-testid="purchase-row">
                      <td data-label="Purchase #">
                        <Link to={`/purchases/${purchase.id}`} className="purchases-page__name-link">
                          {purchase.purchase_number}
                        </Link>
                      </td>
                      <td data-label="Date">{formatDate(purchase.order_date)}</td>
                      <td data-label="Total" className="col-numeric">{formatCurrency(purchase.grand_total)}</td>
                      <td data-label="Due">{purchase.due_date ? formatDate(purchase.due_date) : "\u2014"}</td>
                      <td data-label="Supplier">{purchase.supplier_name}</td>
                      <td data-label="Paid" className="col-numeric">{formatCurrency(purchase.amount_paid)}</td>
                      <td data-label="Balance" className="col-numeric">{formatCurrency(purchase.balance_amount)}</td>
                      <td data-label="Status">
                        <StatusBadge variant={STATUS_BADGE_VARIANT[purchase.status] || "neutral"}>
                          {statusLabel(purchase.status)}
                        </StatusBadge>
                      </td>
                      <td data-label="Payment">
                        <StatusBadge variant={PAYMENT_BADGE_VARIANT[purchase.payment_status] || "neutral"}>
                          {statusLabel(purchase.payment_status)}
                        </StatusBadge>
                      </td>
                      <td className="purchases-page__col-actions" data-label="Actions">
                        <div className="purchases-page__row-actions">
                          <Link to={`/purchases/${purchase.id}`} className="btn btn--secondary btn--sm">
                            View
                          </Link>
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
    </div>
  );
}
