import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import PurchaseTabs from "./PurchaseTabs.jsx";
import Pagination from "../../components/common/Pagination.jsx";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import { formatCurrency, formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { listPurchaseReturns } from "../../api/purchasesService.js";
import "./PurchaseReturnsListPage.css";

const PAGE_SIZE = 20;

const STATUS_TABS = [
  { value: "", label: "All" },
  { value: "REQUESTED", label: "Requested" },
  { value: "APPROVED", label: "Approved" },
  { value: "PROCESSED", label: "Processed" },
  { value: "CANCELLED", label: "Cancelled" },
];

const STATUS_BADGE_VARIANT = {
  REQUESTED: "neutral",
  APPROVED: "warning",
  PROCESSED: "success",
  CANCELLED: "danger",
};

function statusLabel(value) {
  return value[0].toUpperCase() + value.slice(1).toLowerCase();
}

export default function PurchaseReturnsListPage() {
  const [status, setStatus] = useState("");
  const [page, setPage] = useState(1);
  const [data, setData] = useState({ results: [], count: 0 });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchReturns = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await listPurchaseReturns({
        status: status || undefined,
        ordering: "-created_at",
        page,
        page_size: PAGE_SIZE,
      });
      setData(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load purchase returns."));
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

  const returns = data.results || [];

  return (
    <div className="purchase-returns-page">
      <PurchaseTabs />

      <div className="purchase-returns-page__header">
        <div>
          <h1 className="purchase-returns-page__title">Purchase Returns</h1>
          <p className="purchase-returns-page__subtitle">
            {data.count ?? 0} return{data.count === 1 ? "" : "s"} — goods sent back to suppliers
          </p>
        </div>
      </div>

      <div className="purchase-returns-page__status-tabs" role="tablist" aria-label="Filter by status">
        {STATUS_TABS.map((tab) => (
          <button
            key={tab.value || "all"}
            type="button"
            role="tab"
            aria-selected={status === tab.value}
            className={`purchase-returns-page__status-tab${status === tab.value ? " purchase-returns-page__status-tab--active" : ""}`}
            onClick={() => setStatus(tab.value)}
          >
            {tab.label}
          </button>
        ))}
      </div>

      <div className="purchase-returns-page__table-card">
        {error && <p className="purchase-returns-page__error">{error}</p>}

        {!error && isLoading && <p className="purchase-returns-page__loading">Loading returns...</p>}

        {!error && !isLoading && returns.length === 0 && (
          <div className="empty-state">
            <p className="empty-state__title">No returns {status ? `with status "${statusLabel(status)}"` : "yet"}</p>
            <p className="empty-state__detail">Create a return from a purchase's detail page.</p>
          </div>
        )}

        {!error && !isLoading && returns.length > 0 && (
          <>
            <div className="purchase-returns-page__table-wrap">
              <table className="purchase-returns-page__table">
                <thead>
                  <tr>
                    <th>Return #</th>
                    <th>Purchase #</th>
                    <th>Supplier</th>
                    <th>Date</th>
                    <th>Reason</th>
                    <th className="col-numeric">Gross Value</th>
                    <th className="col-numeric">Deductions</th>
                    <th className="col-numeric">Net Refund</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {returns.map((ret) => (
                    <tr key={ret.id}>
                      <td>{ret.return_number}</td>
                      <td>
                        <Link to={`/purchases/${ret.purchase}`} className="purchase-returns-page__link">
                          {ret.purchase_number}
                        </Link>
                      </td>
                      <td>{ret.supplier_name}</td>
                      <td>{formatDate(ret.return_date)}</td>
                      <td className="purchase-returns-page__reason">{ret.reason}</td>
                      <td className="col-numeric">{formatCurrency(ret.gross_return_value)}</td>
                      <td className="col-numeric">{formatCurrency((Number(ret.deduction_amount) || 0) + (Number(ret.transport_charges) || 0))}</td>
                      <td className="col-numeric">{formatCurrency(ret.total_return_amount)}</td>
                      <td>
                        <StatusBadge variant={STATUS_BADGE_VARIANT[ret.status] || "neutral"}>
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
