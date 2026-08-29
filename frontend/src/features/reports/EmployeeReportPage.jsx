import { useEffect, useState } from "react";
import ReportsTabs from "./ReportsTabs.jsx";
import { ReportPrintHeader, ReportPrintFooter } from "./components/ReportPrintChrome.jsx";
import ReportFilterBar from "./components/ReportFilterBar.jsx";
import StatCard from "./components/StatCard.jsx";
import ReportTable from "./components/ReportTable.jsx";
import useReportDateRange from "./hooks/useReportDateRange.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { getEmployeeReport, downloadEmployeeReport } from "../../api/reportsService.js";
import "./ReportsShared.css";

const STATEMENT_COLUMNS = [
  { key: "employee_code", label: "Emp Code" },
  { key: "employee", label: "Employee" },
  { key: "department", label: "Department" },
  { key: "total_earned", label: "Earned", type: "currency", align: "right" },
  { key: "total_paid", label: "Paid", type: "currency", align: "right" },
  { key: "total_advances", label: "Advances", type: "currency", align: "right" },
  { key: "outstanding_advance", label: "Outstanding Advance", type: "currency", align: "right" },
  { key: "total_deductions", label: "Deductions", type: "currency", align: "right" },
  { key: "current_payable", label: "Current Payable", type: "currency", align: "right" },
];

export default function EmployeeReportPage() {
  const range = useReportDateRange("this_month");
  const [data, setData] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let isMounted = true;
    setIsLoading(true);
    setError("");
    getEmployeeReport(range.params)
      .then((result) => { if (isMounted) setData(result); })
      .catch((err) => { if (isMounted) setError(getApiErrorMessage(err, "Couldn't load the Employee Report.")); })
      .finally(() => { if (isMounted) setIsLoading(false); });
    return () => { isMounted = false; };
  }, [range.dateRange, range.dateFrom, range.dateTo]);

  const summary = data?.summary;

  return (
    <div className="reports-page">
      <ReportsTabs />
      <ReportPrintHeader title="Employee Report" dateRangeLabel={range.label} />

      <div className="reports-page__header">
        <div>
          <h1 className="reports-page__title">Employee Report</h1>
          <p className="reports-page__subtitle">Earnings, payments, advances, and salary statements per employee</p>
        </div>
      </div>

      <ReportFilterBar
        dateRange={range.dateRange}
        onDateRangeChange={range.setDateRange}
        dateFrom={range.dateFrom}
        onDateFromChange={range.setDateFrom}
        dateTo={range.dateTo}
        onDateToChange={range.setDateTo}
        onDownload={(format) => downloadEmployeeReport(range.params, format)}
      />

      {error && <p className="reports-page__error">{error}</p>}
      {isLoading && !error && <div className="reports-skeleton-row" />}

      {!isLoading && !error && data && (
        <>
          <div className="reports-kpi-grid">
            <StatCard label="Employees" value={summary.employee_count} isCount accent="primary" />
            <StatCard label="Total Earned" value={summary.total_earned} accent="success" />
            <StatCard label="Total Paid" value={summary.total_paid} accent="success" />
            <StatCard label="Advances Given" value={summary.total_advances_given} accent="warning" />
            <StatCard label="Outstanding Advances" value={summary.outstanding_advance_total} accent="warning" />
            <StatCard label="Bonuses" value={summary.total_bonuses} accent="accent" />
            <StatCard label="Overtime" value={summary.total_overtime} accent="accent" />
            <StatCard label="Fines" value={summary.total_fines} accent="danger" />
            <StatCard label="Deductions" value={summary.total_deductions} accent="danger" />
          </div>

          {Object.keys(summary.attendance_summary || {}).length > 0 && (
            <div className="reports-section">
              <div className="reports-section__header">
                <h2 className="reports-section__title">Attendance Summary</h2>
              </div>
              <div className="reports-table-wrapper">
                <table className="reports-table">
                  <thead><tr><th>Status</th><th style={{ textAlign: "right" }}>Days</th></tr></thead>
                  <tbody>
                    {Object.entries(summary.attendance_summary).map(([status, count]) => (
                      <tr key={status}><td>{status}</td><td style={{ textAlign: "right" }}>{count}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          <ReportTable title="Employee Salary Statement" columns={STATEMENT_COLUMNS} rows={data.employee_statements} />
        </>
      )}
    <ReportPrintFooter />
    </div>
  );
}
