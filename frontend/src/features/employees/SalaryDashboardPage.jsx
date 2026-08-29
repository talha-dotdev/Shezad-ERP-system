import { useCallback, useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import SearchBox from "../../components/common/SearchBox.jsx";
import Pagination from "../../components/common/Pagination.jsx";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import { formatCurrency, formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { useToast } from "../../context/ToastContext.jsx";
import {
  getSalaryDashboard,
  listEmployees,
  recordAdvance,
  recordEmployeePayment,
} from "../../api/employeesService.js";
import EmployeesTabs from "./EmployeesTabs.jsx";
import RecordPaymentDialog from "./components/RecordPaymentDialog.jsx";
import RecordAdvanceDialog from "./components/RecordAdvanceDialog.jsx";
import ReceiptDialog from "./components/ReceiptDialog.jsx";
import "./SalaryDashboardPage.css";

const PAGE_SIZE = 20;

const STAT_TILES = [
  { key: "today_payments_total", label: "Today's Payments", accent: "primary", format: "currency" },
  { key: "month_payments_total", label: "This Month's Payments", accent: "accent", format: "currency" },
  { key: "total_payments_all_time", label: "Total Payments (All Time)", accent: "violet", format: "currency" },
  { key: "outstanding_advances_total", label: "Outstanding Advances", accent: "warning", format: "currency" },
  { key: "employees_with_outstanding_advance", label: "Employees With Advance", accent: "danger", format: "number" },
  { key: "employees_paid_today", label: "Employees Paid Today", accent: "primary", format: "number" },
];

const FREQUENCY_OPTIONS = [
  { value: "", label: "All frequencies" },
  { value: "daily", label: "Daily" },
  { value: "weekly", label: "Weekly" },
  { value: "monthly", label: "Monthly" },
  { value: "custom", label: "Custom" },
];

const ADVANCE_OPTIONS = [
  { value: "", label: "All" },
  { value: "true", label: "Has advance" },
  { value: "false", label: "No advance" },
];

function FrequencyBadge({ frequency, label }) {
  const variant = { daily: "accent", weekly: "success", monthly: "primary", custom: "warning" }[frequency] || "neutral";
  return <StatusBadge variant={variant}>{label}</StatusBadge>;
}

export default function SalaryDashboardPage() {
  const { hasPermission } = useAuth();
  const { showToast } = useToast();
  const canRecordPayment = hasPermission("employee.salary.create");
  const canRecordAdvance = hasPermission("employee.salary.advance");

  const [stats, setStats] = useState(null);
  const [statsLoading, setStatsLoading] = useState(true);

  const [search, setSearch] = useState("");
  const [frequency, setFrequency] = useState("");
  const [hasAdvance, setHasAdvance] = useState("");
  const [page, setPage] = useState(1);
  const [data, setData] = useState({ results: [], count: 0 });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const [paymentTarget, setPaymentTarget] = useState(null); // employee object
  const [advanceTarget, setAdvanceTarget] = useState(null);
  const [receiptEntryId, setReceiptEntryId] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [dialogError, setDialogError] = useState("");

  const fetchDashboard = useCallback(async () => {
    setStatsLoading(true);
    try {
      const result = await getSalaryDashboard();
      setStats(result);
    } catch {
      // Stat tiles are supplementary — the list below still works without them.
    } finally {
      setStatsLoading(false);
    }
  }, []);

  const fetchEmployees = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await listEmployees({
        search: search || undefined,
        payment_frequency: frequency || undefined,
        has_advance: hasAdvance || undefined,
        page,
        page_size: PAGE_SIZE,
      });
      setData(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load the salary list."));
    } finally {
      setIsLoading(false);
    }
  }, [search, frequency, hasAdvance, page]);

  useEffect(() => {
    fetchDashboard();
  }, [fetchDashboard]);

  useEffect(() => {
    const timer = setTimeout(fetchEmployees, search ? 300 : 0);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [fetchEmployees]);

  useEffect(() => {
    setPage(1);
  }, [search, frequency, hasAdvance]);

  async function refreshAll() {
    await Promise.all([fetchDashboard(), fetchEmployees()]);
  }

  async function handleRecordPayment(payload) {
    setIsSubmitting(true);
    setDialogError("");
    try {
      const entry = await recordEmployeePayment({ employee: paymentTarget.id, ...payload });
      setPaymentTarget(null);
      showToast("Payment recorded.");
      await refreshAll();
      setReceiptEntryId(entry.id);
    } catch (err) {
      setDialogError(getApiErrorMessage(err, "Couldn't record that payment."));
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleRecordAdvance(payload) {
    setIsSubmitting(true);
    setDialogError("");
    try {
      await recordAdvance({ employee: advanceTarget.id, ...payload });
      setAdvanceTarget(null);
      showToast("Advance recorded.");
      await refreshAll();
    } catch (err) {
      setDialogError(getApiErrorMessage(err, "Couldn't record that advance."));
    } finally {
      setIsSubmitting(false);
    }
  }

  const employees = data.results || [];
  const hasResults = employees.length > 0;
  const activeFilterCount = useMemo(() => [frequency, hasAdvance].filter(Boolean).length, [frequency, hasAdvance]);

  return (
    <div className="salary-page">
      <EmployeesTabs />

      <div className="salary-page__header">
        <div>
          <h1 className="salary-page__title">Salary / Employee Khata</h1>
          <p className="salary-page__subtitle">Payments, advances, and running balances for every employee</p>
        </div>
      </div>

      {!statsLoading && stats && (
        <div className="salary-page__grid">
          {STAT_TILES.map((tile) => (
            <div className={`salary-page__tile salary-page__tile--${tile.accent}`} key={tile.key}>
              <p className="salary-page__tile-value">
                {tile.format === "currency" ? formatCurrency(stats[tile.key]) : stats[tile.key] ?? 0}
              </p>
              <p className="salary-page__tile-label">{tile.label}</p>
            </div>
          ))}
        </div>
      )}

      <div className="salary-page__toolbar">
        <SearchBox placeholder="Search by name, code, mobile..." onChange={setSearch} />

        <select
          className="form-select salary-page__filter"
          value={frequency}
          onChange={(event) => setFrequency(event.target.value)}
          aria-label="Filter by payment frequency"
        >
          {FREQUENCY_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>

        <select
          className="form-select salary-page__filter"
          value={hasAdvance}
          onChange={(event) => setHasAdvance(event.target.value)}
          aria-label="Filter by outstanding advance"
        >
          {ADVANCE_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      </div>

      <div className="salary-page__table-card">
        {error && <p className="salary-page__error">{error}</p>}

        {!error && isLoading && (
          <div className="salary-page__loading">
            {Array.from({ length: 6 }).map((_, index) => (
              <div className="salary-page__skeleton-row" key={index} />
            ))}
          </div>
        )}

        {!error && !isLoading && !hasResults && (
          <div className="empty-state">
            <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.6" aria-hidden="true">
              <circle cx="7.2" cy="6.2" r="2.7" />
              <path d="M2 17c0-2.9 2.3-5.2 5.2-5.2S12.4 14.1 12.4 17" strokeLinecap="round" />
            </svg>
            <p className="empty-state__title">
              {search || activeFilterCount > 0 ? "No matching employees" : "No employees yet"}
            </p>
            <p className="empty-state__detail">
              {search || activeFilterCount > 0
                ? "Try a different search term or clear the filters."
                : "Add employees first, then record their payments here."}
            </p>
          </div>
        )}

        {!error && !isLoading && hasResults && (
          <>
            <div className="salary-page__table-wrap">
              <table className="salary-page__table">
                <thead>
                  <tr>
                    <th>Employee</th>
                    <th>Frequency</th>
                    <th>Rate</th>
                    <th>Balance</th>
                    <th>Outstanding Advance</th>
                    <th>Last Payment</th>
                    <th className="salary-page__col-actions">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {employees.map((employee) => (
                    <tr key={employee.id}>
                      <td>
                        <Link to={`/employees/${employee.id}/khata`} className="salary-page__name-link">
                          {employee.full_name}
                        </Link>
                        <div className="salary-page__employee-code">{employee.employee_code}</div>
                      </td>
                      <td>
                        <FrequencyBadge frequency={employee.payment_frequency} label={employee.payment_frequency_display} />
                      </td>
                      <td>{employee.rate !== null && employee.rate !== undefined ? formatCurrency(employee.rate) : "\u2014"}</td>
                      <td className={Number(employee.current_balance) < 0 ? "salary-page__balance--negative" : ""}>
                        {formatCurrency(employee.current_balance)}
                      </td>
                      <td>
                        {Number(employee.outstanding_advance_total) > 0 ? (
                          <StatusBadge variant="warning">{formatCurrency(employee.outstanding_advance_total)}</StatusBadge>
                        ) : (
                          "\u2014"
                        )}
                      </td>
                      <td>{employee.last_payment_date ? formatDate(employee.last_payment_date) : "\u2014"}</td>
                      <td className="salary-page__col-actions">
                        <div className="salary-page__row-actions">
                          {canRecordPayment && (
                            <button
                              type="button"
                              className="btn btn--primary btn--sm"
                              onClick={() => {
                                setDialogError("");
                                setPaymentTarget(employee);
                              }}
                            >
                              Pay
                            </button>
                          )}
                          {canRecordAdvance && (
                            <button
                              type="button"
                              className="btn btn--secondary btn--sm"
                              onClick={() => {
                                setDialogError("");
                                setAdvanceTarget(employee);
                              }}
                            >
                              Advance
                            </button>
                          )}
                          <Link to={`/employees/${employee.id}/khata`} className="btn btn--secondary btn--sm">
                            Khata
                          </Link>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <Pagination page={page} pageSize={PAGE_SIZE} count={data.count || 0} onPageChange={setPage} />
          </>
        )}
      </div>

      <RecordPaymentDialog
        open={Boolean(paymentTarget)}
        employee={paymentTarget}
        onSubmit={handleRecordPayment}
        onClose={() => setPaymentTarget(null)}
        isSubmitting={isSubmitting}
        error={dialogError}
      />
      <RecordAdvanceDialog
        open={Boolean(advanceTarget)}
        employeeName={advanceTarget?.full_name}
        onSubmit={handleRecordAdvance}
        onClose={() => setAdvanceTarget(null)}
        isSubmitting={isSubmitting}
        error={dialogError}
      />
      <ReceiptDialog open={Boolean(receiptEntryId)} entryId={receiptEntryId} onClose={() => setReceiptEntryId(null)} />
    </div>
  );
}
