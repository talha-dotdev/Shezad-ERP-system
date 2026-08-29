import { useEffect, useState } from "react";
import KhataTabs from "./KhataTabs.jsx";
import StatementTable from "./StatementTable.jsx";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { listCustomers } from "../../api/customersService.js";
import { getCustomerStatement } from "../../api/khataService.js";
import "./KhataShared.css";

export default function CustomerKhataPage() {
  const [customers, setCustomers] = useState([]);
  const [customerId, setCustomerId] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [statement, setStatement] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    listCustomers({ page_size: 200, ordering: "name" })
      .then((result) => setCustomers(result.results || []))
      .catch(() => setCustomers([]));
  }, []);

  useEffect(() => {
    if (!customerId) {
      setStatement(null);
      return;
    }
    let isMounted = true;
    setIsLoading(true);
    setError("");
    getCustomerStatement(customerId, {
      date_from: dateFrom || undefined,
      date_to: dateTo || undefined,
    })
      .then((result) => {
        if (isMounted) setStatement(result);
      })
      .catch((err) => {
        if (isMounted) setError(getApiErrorMessage(err, "Couldn't load this customer's statement."));
      })
      .finally(() => {
        if (isMounted) setIsLoading(false);
      });
    return () => {
      isMounted = false;
    };
  }, [customerId, dateFrom, dateTo]);

  return (
    <div className="khata-page">
      <KhataTabs />

      <div className="khata-page__header">
        <div>
          <h1 className="khata-page__title">Customer Khata</h1>
          <p className="khata-page__subtitle">
            Complete account statement — sales, payments received, refunds, and returns
          </p>
        </div>
        {statement && (
          <button type="button" className="btn btn--secondary" onClick={() => window.print()}>
            Print Statement
          </button>
        )}
      </div>

      <div className="khata-page__account-picker">
        <select className="form-select" value={customerId} onChange={(event) => setCustomerId(event.target.value)}>
          <option value="">Select a customer…</option>
          {customers.map((customer) => (
            <option key={customer.id} value={customer.id}>
              {customer.name}
            </option>
          ))}
        </select>
        <input
          type="date"
          className="form-input"
          value={dateFrom}
          onChange={(event) => setDateFrom(event.target.value)}
          aria-label="From date"
          style={{ maxWidth: 160 }}
        />
        <span>to</span>
        <input
          type="date"
          className="form-input"
          value={dateTo}
          onChange={(event) => setDateTo(event.target.value)}
          aria-label="To date"
          style={{ maxWidth: 160 }}
        />
      </div>

      {error && <p className="khata-page__error">{error}</p>}

      {!customerId && !error && (
        <p className="empty-state__detail">Select a customer above to view their complete account statement.</p>
      )}

      {isLoading && <div className="khata-page__loading"><div className="khata-page__skeleton-row" /></div>}

      {statement && !isLoading && (
        <div className="khata-page__card">
          <h2 style={{ marginTop: 0 }}>{statement.customer_name}</h2>
          <StatementTable
            rows={statement.rows}
            closingBalance={statement.closing_balance}
            closingBalanceLabel={statement.closing_balance_label}
            emptyMessage="No sales, payments, or returns recorded for this customer yet."
          />
        </div>
      )}
    </div>
  );
}
