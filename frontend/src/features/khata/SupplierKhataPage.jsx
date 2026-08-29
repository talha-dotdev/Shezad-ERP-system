import { useEffect, useState } from "react";
import KhataTabs from "./KhataTabs.jsx";
import StatementTable from "./StatementTable.jsx";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { listSuppliers } from "../../api/suppliersService.js";
import { getSupplierStatement } from "../../api/khataService.js";
import "./KhataShared.css";

export default function SupplierKhataPage() {
  const [suppliers, setSuppliers] = useState([]);
  const [supplierId, setSupplierId] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [statement, setStatement] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    listSuppliers({ page_size: 200, ordering: "company_name" })
      .then((result) => setSuppliers(result.results || []))
      .catch(() => setSuppliers([]));
  }, []);

  useEffect(() => {
    if (!supplierId) {
      setStatement(null);
      return;
    }
    let isMounted = true;
    setIsLoading(true);
    setError("");
    getSupplierStatement(supplierId, {
      date_from: dateFrom || undefined,
      date_to: dateTo || undefined,
    })
      .then((result) => {
        if (isMounted) setStatement(result);
      })
      .catch((err) => {
        if (isMounted) setError(getApiErrorMessage(err, "Couldn't load this supplier's statement."));
      })
      .finally(() => {
        if (isMounted) setIsLoading(false);
      });
    return () => {
      isMounted = false;
    };
  }, [supplierId, dateFrom, dateTo]);

  return (
    <div className="khata-page">
      <KhataTabs />

      <div className="khata-page__header">
        <div>
          <h1 className="khata-page__title">Supplier Khata</h1>
          <p className="khata-page__subtitle">
            Complete account statement — purchases, payments made, and returns
          </p>
        </div>
        {statement && (
          <button type="button" className="btn btn--secondary" onClick={() => window.print()}>
            Print Statement
          </button>
        )}
      </div>

      <div className="khata-page__account-picker">
        <select className="form-select" value={supplierId} onChange={(event) => setSupplierId(event.target.value)}>
          <option value="">Select a supplier…</option>
          {suppliers.map((supplier) => (
            <option key={supplier.id} value={supplier.id}>
              {supplier.company_name}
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

      {!supplierId && !error && (
        <p className="empty-state__detail">Select a supplier above to view their complete account statement.</p>
      )}

      {isLoading && <div className="khata-page__loading"><div className="khata-page__skeleton-row" /></div>}

      {statement && !isLoading && (
        <div className="khata-page__card">
          <h2 style={{ marginTop: 0 }}>{statement.supplier_name}</h2>
          <StatementTable
            rows={statement.rows}
            closingBalance={statement.closing_balance}
            closingBalanceLabel={statement.closing_balance_label}
            emptyMessage="No purchases, payments, or returns recorded for this supplier yet."
          />
        </div>
      )}
    </div>
  );
}
