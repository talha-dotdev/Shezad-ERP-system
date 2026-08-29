import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import Pagination from "../../components/common/Pagination.jsx";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import ConfirmDialog from "../../components/common/ConfirmDialog.jsx";
import { formatCurrency, formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { useToast } from "../../context/ToastContext.jsx";
import {
  cancelLedgerEntry,
  getEmployeeKhata,
  recordAdvance,
  recordEmployeeCredit,
  recordEmployeePayment,
} from "../../api/employeesService.js";
import RecordPaymentDialog from "./components/RecordPaymentDialog.jsx";
import RecordAdvanceDialog from "./components/RecordAdvanceDialog.jsx";
import RecordCreditDialog from "./components/RecordCreditDialog.jsx";
import ReceiptDialog from "./components/ReceiptDialog.jsx";
import "./EmployeeKhataPage.css";

const PAGE_SIZE = 25;

const ENTRY_TYPE_OPTIONS = [
  { value: "", label: "All types" },
  { value: "earning", label: "Earning" },
  { value: "bonus", label: "Bonus" },
  { value: "overtime", label: "Overtime" },
  { value: "other_earning", label: "Other Earning" },
  { value: "salary_payment", label: "Salary / Wage Payment" },
  { value: "advance", label: "Advance" },
  { value: "fine", label: "Fine" },
  { value: "deduction", label: "Deduction" },
  { value: "other_payment", label: "Other Payment" },
  { value: "adjustment", label: "Adjustment" },
];

const ADVANCE_STATUS_VARIANT = {
  outstanding: "warning",
  partially_settled: "accent",
  settled: "success",
  cancelled: "neutral",
};

export default function EmployeeKhataPage() {
  const { id } = useParams();
  const { hasPermission } = useAuth();
  const { showToast } = useToast();
  const canRecordPayment = hasPermission("employee.salary.create");
  const canRecordAdvance = hasPermission("employee.salary.advance");
  const canCancel = hasPermission("employee.salary.update");

  const [employee, setEmployee] = useState(null);
  const [advances, setAdvances] = useState([]);
  const [entries, setEntries] = useState({ results: [], count: 0 });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const [entryType, setEntryType] = useState("");
  const [dateAfter, setDateAfter] = useState("");
  const [dateBefore, setDateBefore] = useState("");
  const [page, setPage] = useState(1);

  const [showPayment, setShowPayment] = useState(false);
  const [showAdvance, setShowAdvance] = useState(false);
  const [showCredit, setShowCredit] = useState(false);
  const [receiptEntryId, setReceiptEntryId] = useState(null);
  const [cancelTarget, setCancelTarget] = useState(null); // ledger entry
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [dialogError, setDialogError] = useState("");

  const loadKhata = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await getEmployeeKhata(id, {
        entry_type: entryType || undefined,
        date_after: dateAfter || undefined,
        date_before: dateBefore || undefined,
        page,
        page_size: PAGE_SIZE,
      });
      setEmployee(result.employee);
      setAdvances(result.advances || []);
      setEntries(result.entries || { results: [], count: 0 });
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load this employee's Khata."));
    } finally {
      setIsLoading(false);
    }
  }, [id, entryType, dateAfter, dateBefore, page]);

  useEffect(() => {
    loadKhata();
  }, [loadKhata]);

  useEffect(() => {
    setPage(1);
  }, [entryType, dateAfter, dateBefore]);

  async function handleRecordPayment(payload) {
    setIsSubmitting(true);
    setDialogError("");
    try {
      const entry = await recordEmployeePayment({ employee: id, ...payload });
      setShowPayment(false);
      showToast("Payment recorded.");
      await loadKhata();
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
      await recordAdvance({ employee: id, ...payload });
      setShowAdvance(false);
      showToast("Advance recorded.");
      await loadKhata();
    } catch (err) {
      setDialogError(getApiErrorMessage(err, "Couldn't record that advance."));
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleRecordCredit(payload) {
    setIsSubmitting(true);
    setDialogError("");
    try {
      await recordEmployeeCredit({ employee: id, ...payload });
      setShowCredit(false);
      showToast("Earning recorded.");
      await loadKhata();
    } catch (err) {
      setDialogError(getApiErrorMessage(err, "Couldn't record that earning."));
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleConfirmCancel() {
    if (!cancelTarget) return;
    setDialogError("");
    try {
      await cancelLedgerEntry(cancelTarget.id, "Cancelled from Khata page");
      setCancelTarget(null);
      showToast("Entry cancelled.");
      await loadKhata();
    } catch (err) {
      setDialogError(getApiErrorMessage(err, "Couldn't cancel that entry."));
    }
  }

  const entryRows = entries.results || [];
  const hasEntries = entryRows.length > 0;
  const activeFilterCount = useMemo(
    () => [entryType, dateAfter, dateBefore].filter(Boolean).length,
    [entryType, dateAfter, dateBefore]
  );

  if (isLoading && !employee) {
    return (
      <div className="employee-khata-page">
        <p className="employee-khata-page__loading">Loading Khata...</p>
      </div>
    );
  }

  if (error && !employee) {
    return (
      <div className="employee-khata-page">
        <p className="employee-khata-page__breadcrumb">
          <Link to="/employees/salary">Salary / Khata</Link>
        </p>
        <div className="employee-khata-page__error">{error}</div>
      </div>
    );
  }

  return (
    <div className="employee-khata-page">
      <p className="employee-khata-page__breadcrumb">
        <Link to="/employees/salary">Salary / Khata</Link> / {employee?.full_name}
      </p>

      <div className="employee-khata-page__header">
        <div>
          <h1 className="employee-khata-page__title">
            Employee Khata — {employee?.full_name}
          </h1>
          <p className="employee-khata-page__subtitle">
            {employee?.employee_code}
            {employee?.department_name ? ` \u00b7 ${employee.department_name}` : ""}
          </p>
        </div>
        <div className="employee-khata-page__actions">
          <Link to={`/employees/${id}`} className="btn btn--secondary">
            Employee Profile
          </Link>
          {canRecordPayment && (
            <button
              type="button"
              className="btn btn--secondary"
              onClick={() => {
                setDialogError("");
                setShowCredit(true);
              }}
            >
              Record Earning
            </button>
          )}
          {canRecordAdvance && (
            <button
              type="button"
              className="btn btn--secondary"
              onClick={() => {
                setDialogError("");
                setShowAdvance(true);
              }}
            >
              Record Advance
            </button>
          )}
          {canRecordPayment && (
            <button
              type="button"
              className="btn btn--primary"
              onClick={() => {
                setDialogError("");
                setShowPayment(true);
              }}
            >
              Record Payment
            </button>
          )}
        </div>
      </div>

      <div className="employee-khata-page__summary">
        <div className="employee-khata-page__summary-card">
          <p className="employee-khata-page__summary-label">Payment Frequency</p>
          <p className="employee-khata-page__summary-value">{employee?.payment_frequency_display || employee?.payment_frequency}</p>
        </div>
        <div className="employee-khata-page__summary-card">
          <p className="employee-khata-page__summary-label">Rate</p>
          <p className="employee-khata-page__summary-value">
            {employee?.daily_rate || employee?.weekly_rate || employee?.monthly_salary || employee?.custom_payment_amount
              ? formatCurrency(
                  employee.payment_frequency === "daily"
                    ? employee.daily_rate
                    : employee.payment_frequency === "weekly"
                    ? employee.weekly_rate
                    : employee.payment_frequency === "monthly"
                    ? employee.monthly_salary
                    : employee.custom_payment_amount
                )
              : "\u2014"}
          </p>
        </div>
        <div className="employee-khata-page__summary-card">
          <p className="employee-khata-page__summary-label">Current Balance</p>
          <p
            className={`employee-khata-page__summary-value ${
              Number(employee?.current_balance) < 0 ? "employee-khata-page__summary-value--negative" : ""
            }`}
          >
            {formatCurrency(employee?.current_balance)}
          </p>
        </div>
        <div className="employee-khata-page__summary-card">
          <p className="employee-khata-page__summary-label">Outstanding Advance</p>
          <p className="employee-khata-page__summary-value">{formatCurrency(employee?.outstanding_advance_total)}</p>
        </div>
      </div>

      {advances.length > 0 && (
        <section className="employee-khata-page__card">
          <h2 className="dashboard-section__title">Advances</h2>
          <div className="employee-khata-page__advances">
            {advances.map((advance) => (
              <div className="employee-khata-page__advance-row" key={advance.id}>
                <div>
                  <span className="employee-khata-page__advance-amount">{formatCurrency(advance.amount)}</span>
                  <span className="employee-khata-page__advance-date"> on {formatDate(advance.advance_date)}</span>
                  {advance.remaining_amount > 0 && advance.remaining_amount < advance.amount && (
                    <span className="employee-khata-page__advance-remaining">
                      {" "}
                      &middot; {formatCurrency(advance.remaining_amount)} remaining
                    </span>
                  )}
                </div>
                <StatusBadge variant={ADVANCE_STATUS_VARIANT[advance.status] || "neutral"}>
                  {advance.status_display}
                </StatusBadge>
              </div>
            ))}
          </div>
        </section>
      )}

      <section className="employee-khata-page__card">
        <div className="employee-khata-page__card-header">
          <h2 className="dashboard-section__title">Transaction History</h2>
          <div className="employee-khata-page__filters">
            <select
              className="form-select employee-khata-page__filter"
              value={entryType}
              onChange={(event) => setEntryType(event.target.value)}
              aria-label="Filter by transaction type"
            >
              {ENTRY_TYPE_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
            <input
              type="date"
              className="form-input employee-khata-page__filter"
              value={dateAfter}
              onChange={(event) => setDateAfter(event.target.value)}
              aria-label="From date"
            />
            <input
              type="date"
              className="form-input employee-khata-page__filter"
              value={dateBefore}
              onChange={(event) => setDateBefore(event.target.value)}
              aria-label="To date"
            />
          </div>
        </div>

        {dialogError && <p className="employee-khata-page__error">{dialogError}</p>}

        {!hasEntries && (
          <p className="employee-khata-page__empty">
            {activeFilterCount > 0 ? "No matching transactions." : "No transactions recorded yet."}
          </p>
        )}

        {hasEntries && (
          <>
            <div className="employee-khata-page__table-wrap">
              <table className="employee-khata-page__table">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Type</th>
                    <th>Reference / Notes</th>
                    <th>Debit</th>
                    <th>Credit</th>
                    <th>Balance</th>
                    <th className="employee-khata-page__col-actions">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {entryRows.map((entry) => (
                    <tr key={entry.id} className={entry.is_cancelled ? "employee-khata-page__row--cancelled" : ""}>
                      <td>{formatDate(entry.transaction_date)}</td>
                      <td>
                        {entry.entry_type_display}
                        {entry.period_label ? <div className="employee-khata-page__period">{entry.period_label}</div> : null}
                        {entry.is_cancelled && <StatusBadge variant="neutral">Cancelled</StatusBadge>}
                      </td>
                      <td>
                        {entry.reference || "\u2014"}
                        {entry.notes ? <div className="employee-khata-page__notes">{entry.notes}</div> : null}
                      </td>
                      <td className="employee-khata-page__amount employee-khata-page__amount--debit">
                        {entry.debit ? formatCurrency(entry.debit) : "\u2014"}
                      </td>
                      <td className="employee-khata-page__amount employee-khata-page__amount--credit">
                        {entry.credit ? formatCurrency(entry.credit) : "\u2014"}
                      </td>
                      <td className="employee-khata-page__amount">{formatCurrency(entry.balance_after)}</td>
                      <td className="employee-khata-page__col-actions">
                        <div className="employee-khata-page__row-actions">
                          {entry.direction === "debit" && (
                            <button
                              type="button"
                              className="btn btn--secondary btn--sm"
                              onClick={() => setReceiptEntryId(entry.id)}
                            >
                              Receipt
                            </button>
                          )}
                          {canCancel && !entry.is_cancelled && (
                            <button
                              type="button"
                              className="btn btn--danger btn--sm"
                              onClick={() => setCancelTarget(entry)}
                            >
                              Cancel
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <Pagination page={page} pageSize={PAGE_SIZE} count={entries.count || 0} onPageChange={setPage} />
          </>
        )}
      </section>

      <RecordPaymentDialog
        open={showPayment}
        employee={employee}
        onSubmit={handleRecordPayment}
        onClose={() => setShowPayment(false)}
        isSubmitting={isSubmitting}
        error={dialogError}
      />
      <RecordAdvanceDialog
        open={showAdvance}
        employeeName={employee?.full_name}
        onSubmit={handleRecordAdvance}
        onClose={() => setShowAdvance(false)}
        isSubmitting={isSubmitting}
        error={dialogError}
      />
      <RecordCreditDialog
        open={showCredit}
        employeeName={employee?.full_name}
        onSubmit={handleRecordCredit}
        onClose={() => setShowCredit(false)}
        isSubmitting={isSubmitting}
        error={dialogError}
      />
      <ReceiptDialog open={Boolean(receiptEntryId)} entryId={receiptEntryId} onClose={() => setReceiptEntryId(null)} />

      <ConfirmDialog
        open={Boolean(cancelTarget)}
        title="Cancel this transaction?"
        message={
          dialogError ||
          "This reverses its effect on the running balance and marks it cancelled — the record itself stays visible for audit."
        }
        confirmLabel="Cancel Entry"
        tone="danger"
        onConfirm={handleConfirmCancel}
        onCancel={() => {
          setCancelTarget(null);
          setDialogError("");
        }}
      />
    </div>
  );
}
