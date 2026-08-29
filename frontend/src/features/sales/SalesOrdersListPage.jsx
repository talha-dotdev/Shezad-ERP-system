import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import SearchBox from "../../components/common/SearchBox.jsx";
import Pagination from "../../components/common/Pagination.jsx";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import { formatCurrency, formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { listSalesOrders } from "../../api/salesService.js";
import SalesTabs from "./SalesTabs.jsx";
import "./SalesOrdersListPage.css";

const PAGE_SIZE = 20;

const SORT_COLUMNS = [
  { key: "sale_number", label: "Sale #" },
  { key: "sale_date", label: "Date" },
  { key: "grand_total", label: "Total" },
  { key: "amount_due", label: "Due" },
];

const NUMERIC_SORT_KEYS = new Set(["grand_total", "amount_due"]);

const STATUS_TABS = [
  { value: "", label: "All" },
  { value: "draft", label: "Draft" },
  { value: "confirmed", label: "Confirmed" },
  { value: "partially_delivered", label: "Partially Delivered" },
  { value: "delivered", label: "Delivered" },
  { value: "completed", label: "Completed" },
  { value: "cancelled", label: "Cancelled" },
];

const STATUS_VARIANT = {
  draft: "neutral",
  confirmed: "primary",
  partially_delivered: "warning",
  delivered: "success",
  completed: "success",
  cancelled: "danger",
};

const PAYMENT_STATUS_VARIANT = {
  unpaid: "danger",
  partially_paid: "warning",
  paid: "success",
  overdue: "danger",
  returned: "accent",
};

function statusLabel(value) {
  return value.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

export default function SalesOrdersListPage() {
  const navigate = useNavigate();
  const { hasPermission } = useAuth();
  const canCreate = hasPermission("sale.create");

  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [ordering, setOrdering] = useState("-sale_date");
  const [page, setPage] = useState(1);

  const [data, setData] = useState({ results: [], count: 0 });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchOrders = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await listSalesOrders({
        search: search || undefined,
        status: status || undefined,
        ordering,
        page,
        page_size: PAGE_SIZE,
      });
      if (!result || !Array.isArray(result.results)) {
        console.error("Unexpected sales orders API response shape:", result);
        throw new Error("Unexpected response from the server.");
      }
      setData(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load sales orders."));
      setData({ results: [], count: 0 });
    } finally {
      setIsLoading(false);
    }
  }, [search, status, ordering, page]);

  useEffect(() => {
    const timer = setTimeout(fetchOrders, search ? 300 : 0);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetchOrders]);

  useEffect(() => {
    setPage(1);
  }, [search, status, ordering]);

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

  const orders = data.results || [];
  const hasResults = orders.length > 0;
  const hasFilters = useMemo(() => Boolean(status), [status]);

  return (
    <div className="sales-orders-page">
      <SalesTabs />
      <div className="sales-orders-page__header">
        <div>
          <h1 className="sales-orders-page__title">Sales</h1>
          <p className="sales-orders-page__subtitle">
            {data.count ?? 0} sale{data.count === 1 ? "" : "s"}
            {hasFilters ? " \u00b7 filtered" : ""}
            {" \u00b7 orders, deliveries, returns, and payments"}
          </p>
        </div>
        {canCreate && (
          <button type="button" className="btn btn--primary" onClick={() => navigate("/sales/orders/new")}>
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
              <path d="M10 4.5v11M4.5 10h11" strokeLinecap="round" />
            </svg>
            New Sale
          </button>
        )}
      </div>

      <div className="sales-orders-page__toolbar">
        <SearchBox placeholder="Search by sale number, customer name or phone..." onChange={setSearch} />

        <div className="sales-orders-page__status-tabs" role="tablist" aria-label="Filter by status">
          {STATUS_TABS.map((tab) => (
            <button
              key={tab.value || "all"}
              type="button"
              role="tab"
              aria-selected={status === tab.value}
              className={`sales-orders-page__status-tab${status === tab.value ? " sales-orders-page__status-tab--active" : ""}`}
              onClick={() => setStatus(tab.value)}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      <div className="sales-orders-page__table-card">
        {error && <p className="sales-orders-page__error">{error}</p>}

        {!error && isLoading && (
          <div className="sales-orders-page__loading">
            {Array.from({ length: 6 }).map((_, index) => (
              <div className="sales-orders-page__skeleton-row" key={index} />
            ))}
          </div>
        )}

        {!error && !isLoading && !hasResults && (
          <div className="empty-state">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
              <path d="M3 5h14v11H3z" />
              <path d="M3 8.5h14M7 12h6" strokeLinecap="round" />
            </svg>
            <p className="empty-state__title">{search || hasFilters ? "No matching sales" : "No sales yet"}</p>
            <p className="empty-state__detail">
              {search || hasFilters
                ? "Try a different search term or clear the filters."
                : "Create your first sale to start tracking orders, deliveries, and payments."}
            </p>
            {!(search || hasFilters) && (
              <button type="button" className="btn btn--primary empty-state__action" onClick={() => navigate("/sales/orders/new")}>
                New Sale
              </button>
            )}
          </div>
        )}

        {!error && !isLoading && hasResults && (
          <>
            <div className="sales-orders-page__table-wrap">
              <table className="sales-orders-page__table">
                <thead>
                  <tr>
                    {SORT_COLUMNS.map((column) => (
                      <th key={column.key} className={NUMERIC_SORT_KEYS.has(column.key) ? "col-numeric" : undefined}>
                        <button
                          type="button"
                          className="sales-orders-page__sort-btn"
                          onClick={() => toggleSort(column.key)}
                        >
                          {column.label}
                          <span className="sales-orders-page__sort-icon">{sortIndicator(column.key)}</span>
                        </button>
                      </th>
                    ))}
                    <th>Customer</th>
                    <th className="col-numeric">Paid</th>
                    <th>Payment</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {orders.map((order) => (
                    <tr key={order.id} data-testid="sales-order-row">
                      <td data-label="Sale #">
                        <Link to={`/sales/orders/${order.id}`} className="sales-orders-page__name-link">
                          {order.sale_number}
                        </Link>
                      </td>
                      <td data-label="Date">{formatDate(order.sale_date)}</td>
                      <td data-label="Total" className="col-numeric">{formatCurrency(order.grand_total)}</td>
                      <td data-label="Due" className="col-numeric">{formatCurrency(order.amount_due)}</td>
                      <td data-label="Customer">{order.customer_name}</td>
                      <td data-label="Paid" className="col-numeric">{formatCurrency(order.amount_paid)}</td>
                      <td data-label="Payment">
                        <StatusBadge variant={PAYMENT_STATUS_VARIANT[order.payment_status] || "neutral"}>
                          {statusLabel(order.payment_status)}
                        </StatusBadge>
                      </td>
                      <td data-label="Status">
                        <StatusBadge variant={STATUS_VARIANT[order.status] || "neutral"}>
                          {statusLabel(order.status)}
                        </StatusBadge>
                        {order.has_returns && order.payment_status !== "returned" && (
                          <StatusBadge variant="danger">Returned</StatusBadge>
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
    </div>
  );
}
