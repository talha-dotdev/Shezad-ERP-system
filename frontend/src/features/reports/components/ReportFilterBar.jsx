import { useState } from "react";
import toast from "react-hot-toast";

const RANGE_OPTIONS = [
  { value: "today", label: "Today" },
  { value: "yesterday", label: "Yesterday" },
  { value: "this_week", label: "This Week" },
  { value: "this_month", label: "This Month" },
  { value: "previous_month", label: "Previous Month" },
  { value: "this_year", label: "This Year" },
  { value: "custom", label: "Custom Range" },
];

/**
 * Shared across every Reports page: date-range picker (Today / This
 * Week / This Month / .../ Custom — module brief Section 14) plus
 * Export PDF/Excel/CSV and Print actions (Sections 10, 15). A page
 * supplies its own `onDownload(format)` (usually a thin wrapper around
 * the matching reportsService.js download function) so this component
 * never needs to know which report it's attached to.
 *
 * Hidden entirely on print via .reports-filter-bar in
 * ReportsShared.css, so only the report content itself ever prints.
 */
export default function ReportFilterBar({
  dateRange,
  onDateRangeChange,
  dateFrom,
  onDateFromChange,
  dateTo,
  onDateToChange,
  onDownload,
  extraFilters = null,
  showDateRange = true,
}) {
  const [isDownloading, setIsDownloading] = useState("");

  async function handleDownload(format) {
    if (!onDownload) return;
    setIsDownloading(format);
    try {
      await onDownload(format);
    } catch (err) {
      toast.error(err?.response?.data?.error?.message || `Couldn't generate the ${format.toUpperCase()} file.`);
    } finally {
      setIsDownloading("");
    }
  }

  return (
    <div className="reports-filter-bar">
      {showDateRange && (
        <div className="reports-filter-bar__group">
          <select
            className="form-select"
            value={dateRange}
            onChange={(event) => onDateRangeChange(event.target.value)}
            aria-label="Date range"
          >
            {RANGE_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>{opt.label}</option>
            ))}
          </select>
          {dateRange === "custom" && (
            <>
              <input
                type="date"
                className="form-input"
                value={dateFrom}
                onChange={(event) => onDateFromChange(event.target.value)}
                aria-label="From date"
                style={{ minWidth: 150 }}
              />
              <span className="reports-table__muted">to</span>
              <input
                type="date"
                className="form-input"
                value={dateTo}
                onChange={(event) => onDateToChange(event.target.value)}
                aria-label="To date"
                style={{ minWidth: 150 }}
              />
            </>
          )}
        </div>
      )}

      {extraFilters}

      <div className="reports-filter-bar__spacer" />

      <div className="reports-filter-bar__exports">
        <button type="button" className="btn btn--secondary" onClick={() => window.print()}>
          Print
        </button>
        {onDownload && (
          <>
            <button type="button" className="btn btn--secondary" disabled={isDownloading === "csv"} onClick={() => handleDownload("csv")}>
              {isDownloading === "csv" ? "Preparing…" : "Export CSV"}
            </button>
            <button type="button" className="btn btn--secondary" disabled={isDownloading === "xlsx"} onClick={() => handleDownload("xlsx")}>
              {isDownloading === "xlsx" ? "Preparing…" : "Export Excel"}
            </button>
            <button type="button" className="btn btn--primary" disabled={isDownloading === "pdf"} onClick={() => handleDownload("pdf")}>
              {isDownloading === "pdf" ? "Preparing…" : "Export PDF"}
            </button>
          </>
        )}
      </div>
    </div>
  );
}
