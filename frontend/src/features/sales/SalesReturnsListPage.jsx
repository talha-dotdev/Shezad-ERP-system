import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import SearchBox from "../../components/common/SearchBox.jsx";
import Pagination from "../../components/common/Pagination.jsx";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import { formatCurrency, formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { listSalesReturns } from "../../api/salesService.js";
import SalesTabs from "./SalesTabs.jsx";
import "./SalesReturnsListPage.css";

const PAGE_SIZE = 20;

const STATUS_TABS = [
  { value: "", label: "All" },
  { value: "requested", label: "Requested" },
  { value: "approved", label: "Approved" },
  { value: "processed", label: "Processed" },
  { value: "cancelled", label: "Cancelled" },
];

const STATUS_VARIANT = {
  requested: "warning",
  approved: "primary",
  processed: "success",
  cancelled: "danger",
};

function statusLabel(value) {
  return (value || "").replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

function returnValue(sales_return) {
  return (sales_return.items || []).reduce((sum, line) => {
    const rate = Number(line.rate ?? 0);
    return sum + Number(line.quantity_returned || 0) * rate;
  }, 0);
}

export default function SalesReturnsListPage() {
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);

  const [data, setData] = useState({ results: [], count: 0 });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchReturns = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await listSalesReturns(null, {
        status: status || undefined,
        page,
        page_size: PAGE_SIZE,
      });
      setData(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load returns."));
      setData({ results: [], count: 0 });
    } finally {
      setIsLoading(false);
    }
  }, [status, page]);

  useEffect(() => {
    fetchReturns();
  }, [fetchReturns]);

  useEffect(() => {
    setPage(1);
  }, [status]);

  // The API doesn't support a text search on returns yet, so this
  // filters the current page client-side by return/sale number or
  // customer name — a reasonable stopgap given how few returns most
  // orgs will have compared to sales.
  const visibleResults = (data.results || []).filter((r) => {
    if (!search) return true;
    const haystack = `${r.return_number} ${r.sale_number || ""} ${r.customer?.name || ""}`.toLowerCase();
    return haystack.includes(search.toLowerCase());
  });

  return (
    <div className="sales-returns-page">
      <SalesTabs />
      <div className="sales-returns-page__header">
        <div>
          <h1 className="sales-returns-page__title">Returns</h1>
          <p className="sales-returns-page__subtitle">
            {data.count ?? 0} return{data.count === 1 ? "" : "s"} across all sales
          </p>
        </div>
      </div>

      <div className="sales-returns-page__toolbar">
        <SearchBox placeholder="Search by return #, sale #, or customer..." onChange={setSearch} />
        <div className="sales-returns-page__status-tabs" role="tablist" aria-label="Filter by status">
          {STATUS_TABS.map((tab) => (
            <button
              key={tab.value || "all"}
              type="button"
              role="tab"
              aria-selected={status === tab.value}
              className={`sales-returns-page__status-tab${status === tab.value ? " sales-returns-page__status-tab--active" : ""}`}
              onClick={() => setStatus(tab.value)}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      <div className="sales-returns-page__table-card">
        {error && <p className="sales-returns-page__error">{error}</p>}

        {!error && isLoading && (
          <div className="sales-returns-page__loading">
            {Array.from({ length: 5 }).map((_, index) => (
              <div className="sales-returns-page__skeleton-row" key={index} />
            ))}
          </div>
        )}

        {!error && !isLoading && visibleResults.length === 0 && (
          <div className="empty-state">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
              <path d="M4 10a6 6 0 1 1 2 4.5M4 10V6M4 10h4" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
            <p className="empty-state__title">{search || status ? "No matching returns" : "No returns yet"}</p>
            <p className="empty-state__detail">
              Returns are requested from a sale's detail page once items have been delivered.
            </p>
          </div>
        )}

        {!error && !isLoading && visibleResults.length > 0 && (
          <>
            <div className="sales-returns-page__table-wrap">
              <table className="sales-returns-page__table">
                <thead>
                  <tr>
                    <th>Return #</th>
                    <th>Sale</th>
                    <th>Customer</th>
                    <th>Date</th>
                    <th className="col-numeric">Est. Value</th>
                    <th>Condition</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {visibleResults.map((ret) => (
                    <tr key={ret.id}>
                      <td data-label="Return #">{ret.return_number}</td>
                      <td data-label="Sale">
                        <Link to={`/sales/orders/${ret.sale}`} className="sales-returns-page__name-link">
                          {ret.sale_number || ret.sale}
                        </Link>
                      </td>
                      <td data-label="Customer">{ret.customer?.name || "Walk-in"}</td>
                      <td data-label="Date">{formatDate(ret.return_date)}</td>
                      <td data-label="Est. Value" className="col-numeric">{formatCurrency(returnValue(ret))}</td>
                      <td data-label="Condition">{statusLabel(ret.condition)}</td>
                      <td data-label="Status">
                        <StatusBadge variant={STATUS_VARIANT[ret.status] || "neutral"}>
                          {statusLabel(ret.status)}
                        </StatusBadge>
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
