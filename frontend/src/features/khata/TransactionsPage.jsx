import { useCallback, useEffect, useState } from "react";
import KhataTabs from "./KhataTabs.jsx";
import Pagination from "../../components/common/Pagination.jsx";
import { formatCurrency, formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { listKhataTransactions } from "../../api/khataService.js";
import "./KhataShared.css";

const PAGE_SIZE = 20;

const ACCOUNT_TYPE_LABELS = { customer: "Customer", supplier: "Supplier", employee: "Employee", loan: "Loan" };

export default function TransactionsPage() {
  const [accountType, setAccountType] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [page, setPage] = useState(1);

  const [data, setData] = useState({ results: [], count: 0 });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchTransactions = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await listKhataTransactions({
        account_type: accountType || undefined,
        date_from: dateFrom || undefined,
        date_to: dateTo || undefined,
        page,
        page_size: PAGE_SIZE,
      });
      setData(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load transactions."));
      setData({ results: [], count: 0 });
    } finally {
      setIsLoading(false);
    }
  }, [accountType, dateFrom, dateTo, page]);

  useEffect(() => {
    fetchTransactions();
  }, [fetchTransactions]);

  useEffect(() => {
    setPage(1);
  }, [accountType, dateFrom, dateTo]);

  return (
    <div className="khata-page">
      <KhataTabs />

      <div className="khata-page__header">
        <div>
          <h1 className="khata-page__title">Transactions</h1>
          <p className="khata-page__subtitle">Every Khata-relevant money movement, in one place</p>
        </div>
      </div>

      <div className="khata-page__toolbar">
        <select className="form-select khata-page__filter" value={accountType} onChange={(event) => setAccountType(event.target.value)}>
          <option value="">All Account Types</option>
          <option value="customer">Customer</option>
          <option value="supplier">Supplier</option>
          <option value="employee">Employee</option>
          <option value="loan">Loan</option>
        </select>
        <input type="date" className="form-input" value={dateFrom} onChange={(event) => setDateFrom(event.target.value)} aria-label="From date" style={{ maxWidth: 160 }} />
        <span>to</span>
        <input type="date" className="form-input" value={dateTo} onChange={(event) => setDateTo(event.target.value)} aria-label="To date" style={{ maxWidth: 160 }} />
      </div>

      {error && <p className="khata-page__error">{error}</p>}

      {isLoading && (
        <div className="khata-page__loading">
          {Array.from({ length: 6 }).map((_, index) => (
            <div className="khata-page__skeleton-row" key={index} />
          ))}
        </div>
      )}

      {!isLoading && !error && (
        <div className="khata-page__card">
          {data.results.length === 0 ? (
            <div className="empty-state">
              <p className="empty-state__title">No transactions found</p>
              <p className="empty-state__detail">Try widening the date range or clearing filters.</p>
            </div>
          ) : (
            <>
              <div className="khata-page__table-wrap">
                <table className="khata-table">
                  <thead>
                    <tr>
                      <th>Date</th>
                      <th>Account</th>
                      <th>Type</th>
                      <th>Description</th>
                      <th>Reference</th>
                      <th className="col-numeric">Debit</th>
                      <th className="col-numeric">Credit</th>
                      <th className="col-numeric">Balance</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.results.map((row, index) => (
                      <tr key={`${row.source}-${row.source_id}-${index}`}>
                        <td>{formatDate(row.date)}</td>
                        <td>{row.account} <span style={{ color: "var(--text-secondary)" }}>({ACCOUNT_TYPE_LABELS[row.account_type]})</span></td>
                        <td>{row.type}</td>
                        <td className="khata-table__wrap">{row.description}</td>
                        <td>{row.reference || "—"}</td>
                        <td className="khata-table__debit">{Number(row.debit) > 0 ? formatCurrency(row.debit) : "—"}</td>
                        <td className="khata-table__credit">{Number(row.credit) > 0 ? formatCurrency(row.credit) : "—"}</td>
                        <td className="khata-table__balance">{formatCurrency(row.balance)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <Pagination page={page} pageSize={PAGE_SIZE} count={data.count} onPageChange={setPage} />
            </>
          )}
        </div>
      )}
    </div>
  );
}
