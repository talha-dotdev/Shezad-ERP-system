import { useEffect, useState } from "react";
import ReportsTabs from "./ReportsTabs.jsx";
import { ReportPrintHeader, ReportPrintFooter } from "./components/ReportPrintChrome.jsx";
import ReportFilterBar from "./components/ReportFilterBar.jsx";
import StatCard from "./components/StatCard.jsx";
import ReportTable from "./components/ReportTable.jsx";
import useReportDateRange from "./hooks/useReportDateRange.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { getPaymentReport, downloadPaymentReport } from "../../api/reportsService.js";
import "./ReportsShared.css";

const COLUMNS = [
  { key: "date", label: "Date", type: "date" },
  { key: "reference", label: "Reference" },
  { key: "entity", label: "Entity" },
  { key: "type", label: "Type" },
  { key: "amount", label: "Amount", type: "currency", align: "right" },
  { key: "method", label: "Method" },
  { key: "notes", label: "Notes", type: "wrap" },
];

const ENTITY_OPTIONS = [
  { value: "", label: "All Entities" },
  { value: "customer", label: "Customers" },
  { value: "supplier", label: "Suppliers" },
  { value: "employee", label: "Employees" },
  { value: "loan", label: "Loans" },
];

export default function PaymentReportPage() {
  const range = useReportDateRange("this_month");
  const [entityType, setEntityType] = useState("");
  const [data, setData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const params = { ...range.params, entity_type: entityType || undefined };

  useEffect(() => {
    let isMounted = true;
    setIsLoading(true);
    setError("");
    getPaymentReport(params)
      .then((result) => { if (isMounted) setData(result); })
      .catch((err) => { if (isMounted) setError(getApiErrorMessage(err, "Couldn't load the Payment Report.")); })
      .finally(() => { if (isMounted) setIsLoading(false); });
    return () => { isMounted = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [range.dateRange, range.dateFrom, range.dateTo, entityType]);

  const summary = data?.summary;

  return (
    <div className="reports-page">
      <ReportsTabs />
      <ReportPrintHeader title="Payment Report" dateRangeLabel={range.label} />

      <div className="reports-page__header">
        <div>
          <h1 className="reports-page__title">Payment Report</h1>
          <p className="reports-page__subtitle">Actual money movement — customer, supplier, employee, and loan payments</p>
        </div>
      </div>

      <ReportFilterBar
        dateRange={range.dateRange}
        onDateRangeChange={range.setDateRange}
        dateFrom={range.dateFrom}
        onDateFromChange={range.setDateFrom}
        dateTo={range.dateTo}
        onDateToChange={range.setDateTo}
        onDownload={(format) => downloadPaymentReport(params, format)}
        extraFilters={
          <select className="form-select" value={entityType} onChange={(e) => setEntityType(e.target.value)} aria-label="Entity type">
            {ENTITY_OPTIONS.map((opt) => <option key={opt.value} value={opt.value}>{opt.label}</option>)}
          </select>
        }
      />

      {error && <p className="reports-page__error">{error}</p>}
      {isLoading && !error && <div className="reports-skeleton-row" />}

      {!isLoading && !error && data && (
        <>
          <div className="reports-kpi-grid">
            <StatCard label="Total Received" value={summary.total_received} accent="success" />
            <StatCard label="Total Made" value={summary.total_made} accent="warning" />
            <StatCard label="Cash Total" value={summary.cash_total} accent="primary" />
            <StatCard label="Bank Total" value={summary.bank_total} accent="violet" />
          </div>

          <div className="reports-section">
            <div className="reports-section__header"><h2 className="reports-section__title">Payment Method Breakdown</h2></div>
            <div className="reports-table-wrapper">
              <table className="reports-table">
                <thead><tr><th>Method</th><th style={{ textAlign: "right" }}>Total</th></tr></thead>
                <tbody>
                  {data.method_breakdown.length === 0 && <tr><td colSpan={2} className="reports-page__empty">No payments for this period.</td></tr>}
                  {data.method_breakdown.map((row, i) => (
                    <tr key={i}><td>{row.method}</td><td className="reports-table__amount" style={{ textAlign: "right" }}>{row.total}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <ReportTable title="Payments" columns={COLUMNS} rows={data.rows} truncated={data.rows_truncated} />
        </>
      )}
    <ReportPrintFooter />
    </div>
  );
}
