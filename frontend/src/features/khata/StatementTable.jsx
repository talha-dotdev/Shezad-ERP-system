import { formatCurrency, formatDate } from "../../utils/formatCurrency.js";

/**
 * Renders one apps.khata.services statement dict's `rows` (Customer,
 * Supplier, and Employee statements all share this exact row shape —
 * date/type/reference/description/debit/credit/balance — since
 * apps/khata/serializers.py::StatementRowSerializer defines one
 * contract for all three). Reused instead of three near-identical
 * tables.
 */
export default function StatementTable({ rows, closingBalance, closingBalanceLabel, emptyMessage }) {
  if (!rows || rows.length === 0) {
    return <p className="empty-state__detail">{emptyMessage || "No transactions in this period."}</p>;
  }

  return (
    <>
      <div className="khata-page__table-wrap">
        <table className="khata-table">
          <thead>
            <tr>
              <th>Date</th>
              <th>Type</th>
              <th>Reference</th>
              <th>Description</th>
              <th className="col-numeric">Debit</th>
              <th className="col-numeric">Credit</th>
              <th className="col-numeric">Balance</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row, index) => (
              <tr key={`${row.source}-${row.source_id}-${index}`}>
                <td>{formatDate(row.date)}</td>
                <td>{row.type}</td>
                <td>{row.reference || "—"}</td>
                <td className="khata-table__wrap">{row.description}</td>
                <td className="khata-table__debit">{Number(row.debit) > 0 ? formatCurrency(row.debit) : "—"}</td>
                <td className="khata-table__credit">{Number(row.credit) > 0 ? formatCurrency(row.credit) : "—"}</td>
                <td className="khata-table__balance">{formatCurrency(row.balance)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {closingBalance !== undefined && (
        <div className="khata-page__summary-strip" style={{ marginTop: 16, marginBottom: 0 }}>
          <div className="khata-page__summary-item">
            <span className="khata-page__summary-label">Closing Balance</span>
            <span className="khata-page__summary-value">{formatCurrency(closingBalance)}</span>
          </div>
          <div className="khata-page__summary-item">
            <span className="khata-page__summary-label">Status</span>
            <span className="khata-page__summary-value">{closingBalanceLabel}</span>
          </div>
        </div>
      )}
    </>
  );
}
