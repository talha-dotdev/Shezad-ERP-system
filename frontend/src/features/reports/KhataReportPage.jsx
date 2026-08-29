import { useEffect, useState } from "react";
import ReportsTabs from "./ReportsTabs.jsx";
import { ReportPrintHeader, ReportPrintFooter } from "./components/ReportPrintChrome.jsx";
import ReportFilterBar from "./components/ReportFilterBar.jsx";
import StatCard from "./components/StatCard.jsx";
import ReportTable from "./components/ReportTable.jsx";
import useReportDateRange from "./hooks/useReportDateRange.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { getKhataReport, downloadKhataReport } from "../../api/reportsService.js";
import "./ReportsShared.css";

const AGING_LABELS = { current: "Current", "1_30": "1–30 Days", "31_60": "31–60 Days", "61_90": "61–90 Days", "90_plus": "90+ Days" };

const CUSTOMER_COLUMNS = [
  { key: "customer", label: "Customer" }, { key: "customer_code", label: "Code" },
  { key: "outstanding_balance", label: "Outstanding Balance", type: "currency", align: "right" },
];
const SUPPLIER_COLUMNS = [
  { key: "supplier", label: "Supplier" }, { key: "supplier_code", label: "Code" },
  { key: "outstanding_payable", label: "Outstanding Payable", type: "currency", align: "right" },
];
const EMPLOYEE_COLUMNS = [
  { key: "employee", label: "Employee" }, { key: "employee_code", label: "Code" },
  { key: "outstanding_balance", label: "Outstanding Balance", type: "currency", align: "right" },
];
const LOAN_COLUMNS = [
  { key: "loan_number", label: "Loan #" }, { key: "counterparty", label: "Counterparty" }, { key: "direction", label: "Direction" },
  { key: "principal", label: "Principal", type: "currency", align: "right" }, { key: "paid", label: "Paid", type: "currency", align: "right" },
  { key: "remaining", label: "Remaining", type: "currency", align: "right" }, { key: "status", label: "Status" }, { key: "due_date", label: "Due Date", type: "date" },
];
const LEDGER_COLUMNS = [
  { key: "date", label: "Date", type: "date" }, { key: "type", label: "Type" }, { key: "party", label: "Party" },
  { key: "amount", label: "Amount", type: "currency", align: "right" }, { key: "reason", label: "Reason", type: "wrap" }, { key: "reference", label: "Reference" },
];

export default function KhataReportPage() {
  const range = useReportDateRange("this_month");
  const [data, setData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let isMounted = true;
    setIsLoading(true);
    setError("");
    getKhataReport(range.params)
      .then((result) => { if (isMounted) setData(result); })
      .catch((err) => { if (isMounted) setError(getApiErrorMessage(err, "Couldn't load the Khata Report.")); })
      .finally(() => { if (isMounted) setIsLoading(false); });
    return () => { isMounted = false; };
  }, [range.dateRange, range.dateFrom, range.dateTo]);

  const summary = data?.summary;

  return (
    <div className="reports-page">
      <ReportsTabs />
      <ReportPrintHeader title="Khata Report" dateRangeLabel={range.label} />

      <div className="reports-page__header">
        <div>
          <h1 className="reports-page__title">Khata Report</h1>
          <p className="reports-page__subtitle">Customer receivables, supplier payables, employee balances, loans, and the transaction ledger</p>
        </div>
      </div>

      <ReportFilterBar
        dateRange={range.dateRange}
        onDateRangeChange={range.setDateRange}
        dateFrom={range.dateFrom}
        onDateFromChange={range.setDateFrom}
        dateTo={range.dateTo}
        onDateToChange={range.setDateTo}
        onDownload={(format) => downloadKhataReport(range.params, format)}
      />

      {error && <p className="reports-page__error">{error}</p>}
      {isLoading && !error && <div className="reports-skeleton-row" />}

      {!isLoading && !error && data && (
        <>
          <div className="reports-kpi-grid">
            <StatCard label="Customer Receivable" value={summary.customer_receivable} accent="success" />
            <StatCard label="Supplier Payable" value={summary.supplier_payable} accent="warning" />
            <StatCard label="Employee Outstanding" value={summary.employee_outstanding} accent="warning" />
            <StatCard label="Loan Receivable" value={summary.loan_receivable} accent="success" />
            <StatCard label="Loan Payable" value={summary.loan_payable} accent="warning" />
          </div>

          <div className="reports-section">
            <div className="reports-section__header"><h2 className="reports-section__title">Receivables Aging</h2></div>
            <div className="reports-table-wrapper">
              <table className="reports-table">
                <thead><tr>{Object.values(AGING_LABELS).map((l) => <th key={l} style={{ textAlign: "right" }}>{l}</th>)}</tr></thead>
                <tbody><tr>{Object.keys(AGING_LABELS).map((k) => <td key={k} className="reports-table__amount" style={{ textAlign: "right" }}>{data.aging_receivable[k]}</td>)}</tr></tbody>
              </table>
            </div>
          </div>

          <div className="reports-section">
            <div className="reports-section__header"><h2 className="reports-section__title">Payables Aging</h2></div>
            <div className="reports-table-wrapper">
              <table className="reports-table">
                <thead><tr>{Object.values(AGING_LABELS).map((l) => <th key={l} style={{ textAlign: "right" }}>{l}</th>)}</tr></thead>
                <tbody><tr>{Object.keys(AGING_LABELS).map((k) => <td key={k} className="reports-table__amount" style={{ textAlign: "right" }}>{data.aging_payable[k]}</td>)}</tr></tbody>
              </table>
            </div>
          </div>

          <ReportTable title="Customer Receivables" columns={CUSTOMER_COLUMNS} rows={data.customer_receivables} emptyMessage="No outstanding customer balances." />
          <ReportTable title="Supplier Payables" columns={SUPPLIER_COLUMNS} rows={data.supplier_payables} emptyMessage="No outstanding supplier balances." />
          <ReportTable title="Employee Payables" columns={EMPLOYEE_COLUMNS} rows={data.employee_payables} emptyMessage="No outstanding employee balances." />
          <ReportTable title="Loans" columns={LOAN_COLUMNS} rows={data.loans} emptyMessage="No active loans." />
          <ReportTable title="Transaction Ledger — Adjustments" columns={LEDGER_COLUMNS} rows={data.adjustments} emptyMessage="No adjustments for this period." />
        </>
      )}
    <ReportPrintFooter />
    </div>
  );
}
