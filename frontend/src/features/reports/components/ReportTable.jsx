import { formatCurrency, formatDate } from "../../../utils/formatCurrency.js";

/**
 * Generic table for report registers/statements. `columns` is
 * [{key, label, align, type}] where type is "currency" | "date" |
 * "text" (default) | "wrap" (long free text — reason/notes columns
 * that must wrap and never overlap neighboring columns, module brief
 * Section 9's explicit requirement). `rows` is a plain array of
 * objects keyed by each column's `key`.
 */
export default function ReportTable({ title, columns, rows, emptyMessage = "No records for this period.", truncated = false, truncatedMessage }) {
  return (
    <div className="reports-section">
      {title && (
        <div className="reports-section__header">
          <h2 className="reports-section__title">{title}</h2>
        </div>
      )}
      <div className="reports-table-wrapper">
        <table className="reports-table">
          <thead>
            <tr>
              {columns.map((col) => (
                <th key={col.key} style={col.align ? { textAlign: col.align } : undefined}>
                  {col.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 && (
              <tr>
                <td colSpan={columns.length} className="reports-page__empty">{emptyMessage}</td>
              </tr>
            )}
            {rows.map((row, index) => (
              <tr key={row.id ?? index}>
                {columns.map((col) => {
                  const value = row[col.key];
                  let content = value ?? "—";
                  let className = "";
                  if (col.type === "currency") {
                    content = formatCurrency(value);
                    className = "reports-table__amount";
                  } else if (col.type === "date" && value) {
                    content = formatDate(value);
                  } else if (col.type === "wrap") {
                    className = "reports-table__wrap";
                  }
                  return (
                    <td key={col.key} className={className} style={col.align ? { textAlign: col.align } : undefined}>
                      {content}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {truncated && (
        <p className="reports-page__empty" style={{ padding: "10px 18px" }}>
          {truncatedMessage || "Showing the first 500 records for this period. Narrow the date range or filters, or use Export for the full set."}
        </p>
      )}
    </div>
  );
}
