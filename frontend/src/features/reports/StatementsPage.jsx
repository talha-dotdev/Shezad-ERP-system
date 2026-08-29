import { useEffect, useState } from "react";
import ReportsTabs from "./ReportsTabs.jsx";
import ReportFilterBar from "./components/ReportFilterBar.jsx";
import { ReportPrintHeader, ReportPrintFooter } from "./components/ReportPrintChrome.jsx";
import StatementTable from "../khata/StatementTable.jsx";
import useReportDateRange from "./hooks/useReportDateRange.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { formatCurrency } from "../../utils/formatCurrency.js";
import { listCustomers } from "../../api/customersService.js";
import { listSuppliers } from "../../api/suppliersService.js";
import { listEmployees } from "../../api/employeesService.js";
import {
  getCustomerStatementReport, downloadCustomerStatementReport,
  getSupplierStatementReport, downloadSupplierStatementReport,
  getEmployeeStatementReport, downloadEmployeeStatementReport,
} from "../../api/reportsService.js";
import "./ReportsShared.css";

const TYPE_OPTIONS = [
  { value: "customer", label: "Customer Statement" },
  { value: "supplier", label: "Supplier Statement" },
  { value: "employee", label: "Employee Salary Statement" },
];

const MONTHLY_COLUMNS = [
  { key: "month", label: "Month" },
  { key: "total_earnings", label: "Total Earnings" },
  { key: "salary_payments", label: "Salary/Wage Payments" },
  { key: "advances", label: "Advances" },
  { key: "bonuses", label: "Bonuses" },
  { key: "overtime", label: "Overtime" },
  { key: "fines", label: "Fines" },
  { key: "deductions", label: "Deductions" },
  { key: "adjustments", label: "Adjustments" },
  { key: "closing_balance", label: "Closing Balance" },
];

/**
 * Monthly-aggregated view for an Employee Statement spanning more than
 * ~31 days (Reports Polish brief, Sections 5B/6) — apps.reports.services'
 * get_employee_statement_for_reports returns {detail_level: "monthly",
 * monthly_rows: [...]} instead of the usual daily {rows: [...]} shape for
 * a range this long, so this renders a dedicated month-by-month table
 * rather than reusing StatementTable (which expects daily debit/credit
 * rows).
 */
function MonthlyStatementTable({ monthlyRows }) {
  return (
    <div className="reports-table-wrapper">
      <table className="reports-table">
        <thead>
          <tr>{MONTHLY_COLUMNS.map((c) => <th key={c.key} style={c.key !== "month" ? { textAlign: "right" } : undefined}>{c.label}</th>)}</tr>
        </thead>
        <tbody>
          {monthlyRows.length === 0 && (
            <tr><td colSpan={MONTHLY_COLUMNS.length} className="reports-page__empty">No transactions recorded for this period.</td></tr>
          )}
          {monthlyRows.map((row) => (
            <tr key={row.month}>
              {MONTHLY_COLUMNS.map((c) => (
                <td key={c.key} className={c.key !== "month" ? "reports-table__amount" : undefined} style={c.key !== "month" ? { textAlign: "right" } : undefined}>
                  {c.key === "month" ? row.month : formatCurrency(row[c.key])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function StatementsPage() {
  const range = useReportDateRange("this_month");
  const [statementType, setStatementType] = useState("customer");
  const [entities, setEntities] = useState([]);
  const [entityId, setEntityId] = useState("");
  const [statement, setStatement] = useState(null);
  const [selectedEntity, setSelectedEntity] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  // Load the picker list whenever the statement type changes.
  useEffect(() => {
    setEntityId("");
    setStatement(null);
    setSelectedEntity(null);
    setError("");
    const loader = statementType === "customer"
      ? listCustomers({ page_size: 200, ordering: "name" })
      : statementType === "supplier"
        ? listSuppliers({ page_size: 200, ordering: "company_name" })
        : listEmployees({ page_size: 200, ordering: "full_name" });
    loader.then((result) => setEntities(result.results || [])).catch(() => setEntities([]));
  }, [statementType]);

  useEffect(() => {
    if (!entityId) {
      setStatement(null);
      return;
    }
    let isMounted = true;
    setIsLoading(true);
    setError("");

    const getter = statementType === "customer" ? getCustomerStatementReport
      : statementType === "supplier" ? getSupplierStatementReport
        : getEmployeeStatementReport;

    getter(entityId, range.params)
      .then((result) => { if (isMounted) setStatement(result); })
      .catch((err) => { if (isMounted) setError(getApiErrorMessage(err, "Couldn't load this statement.")); })
      .finally(() => { if (isMounted) setIsLoading(false); });
    return () => { isMounted = false; };
  }, [entityId, statementType, range.dateRange, range.dateFrom, range.dateTo]);

  function handleEntityChange(id) {
    setEntityId(id);
    setSelectedEntity(entities.find((e) => e.id === id) || null);
  }

  function handleDownload(format) {
    if (!entityId) return Promise.resolve();
    const downloader = statementType === "customer" ? downloadCustomerStatementReport
      : statementType === "supplier" ? downloadSupplierStatementReport
        : downloadEmployeeStatementReport;
    return downloader(entityId, range.params, format);
  }

  const entityName = selectedEntity
    ? (statementType === "customer" ? selectedEntity.name : statementType === "supplier" ? selectedEntity.company_name : selectedEntity.full_name)
    : "";
  // Employee's own profile photo on their individual statement only
  // (Reports Polish brief, Section 4) — shown on screen and reused as
  // the print header's photo. Absent for customer/supplier statements
  // and for employees with no photo on file.
  const employeePhotoUrl = statementType === "employee" ? selectedEntity?.photo || null : null;

  return (
    <div className="reports-page">
      <ReportsTabs />
      <ReportPrintHeader
        title={statementType === "employee" ? "Employee Salary Statement" : statementType === "supplier" ? "Supplier Statement" : "Customer Statement"}
        dateRangeLabel={range.label}
        meta={entityName ? [[statementType === "employee" ? "Employee" : statementType === "supplier" ? "Supplier" : "Customer", entityName]] : []}
        photoUrl={employeePhotoUrl}
      />

      <div className="reports-page__header">
        <div>
          <h1 className="reports-page__title">Report Downloads / Statements</h1>
          <p className="reports-page__subtitle">Generate a downloadable Customer, Supplier, or Employee statement</p>
        </div>
      </div>

      <div className="reports-filter-bar no-print">
        <div className="reports-filter-bar__group">
          <select className="form-select" value={statementType} onChange={(e) => setStatementType(e.target.value)} aria-label="Statement type">
            {TYPE_OPTIONS.map((opt) => <option key={opt.value} value={opt.value}>{opt.label}</option>)}
          </select>
          <select className="form-select" value={entityId} onChange={(e) => handleEntityChange(e.target.value)} aria-label="Select account">
            <option value="">Select {statementType}…</option>
            {entities.map((entity) => (
              <option key={entity.id} value={entity.id}>
                {statementType === "customer" ? entity.name : statementType === "supplier" ? entity.company_name : entity.full_name}
              </option>
            ))}
          </select>
        </div>
      </div>

      <ReportFilterBar
        dateRange={range.dateRange}
        onDateRangeChange={range.setDateRange}
        dateFrom={range.dateFrom}
        onDateFromChange={range.setDateFrom}
        dateTo={range.dateTo}
        onDateToChange={range.setDateTo}
        onDownload={entityId ? handleDownload : null}
      />

      {error && <p className="reports-page__error">{error}</p>}

      {!entityId && !error && (
        <p className="reports-page__empty">Select an account above to generate its statement.</p>
      )}

      {isLoading && <div className="reports-skeleton-row" />}

      {statement && !isLoading && (
        <div className="reports-section" style={{ padding: 18 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 14, marginBottom: 12 }}>
            {employeePhotoUrl && (
              <img
                src={employeePhotoUrl}
                alt=""
                style={{ width: 56, height: 56, borderRadius: 8, objectFit: "cover", border: "1px solid var(--surface-border)" }}
              />
            )}
            <h2 style={{ margin: 0 }}>{entityName}</h2>
          </div>

          {statement.detail_level === "monthly" ? (
            <>
              <p className="reports-page__empty" style={{ textAlign: "left", padding: "0 0 12px" }}>
                This period spans more than a month, so transactions are grouped by month instead of listed day by day.
                Closing Balance: <strong>{formatCurrency(statement.closing_balance)}</strong> ({statement.closing_balance_label})
              </p>
              <MonthlyStatementTable monthlyRows={statement.monthly_rows} />
            </>
          ) : (
            <StatementTable
              rows={statement.rows}
              closingBalance={statement.closing_balance}
              closingBalanceLabel={statement.closing_balance_label}
              emptyMessage="No transactions recorded for this account yet."
            />
          )}
        </div>
      )}
      <ReportPrintFooter />
    </div>
  );
}
