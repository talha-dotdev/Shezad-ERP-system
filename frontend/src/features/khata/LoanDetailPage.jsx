import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import Modal from "../../components/common/Modal.jsx";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import { formatCurrency, formatDate } from "../../utils/formatCurrency.js";
import { getApiErrorMessage, getApiFieldErrors } from "../../utils/apiError.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { useToast } from "../../context/ToastContext.jsx";
import { getLoan, repayLoan } from "../../api/khataService.js";
import "./KhataShared.css";

const STATUS_VARIANT = {
  active: "success",
  partially_repaid: "warning",
  fully_repaid: "neutral",
  overdue: "danger",
  cancelled: "neutral",
};

function statusLabel(value) {
  return value
    .split("_")
    .map((word) => word[0].toUpperCase() + word.slice(1))
    .join(" ");
}

export default function LoanDetailPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { hasPermission } = useAuth();
  const { showToast } = useToast();
  const canRepay = hasPermission("khata.loan.repay");

  const [loan, setLoan] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  const [isRepayOpen, setIsRepayOpen] = useState(false);
  const [repayForm, setRepayForm] = useState({ amount: "", payment_method: "cash", payment_date: "", reference: "", notes: "" });
  const [repayError, setRepayError] = useState("");
  const [isSaving, setIsSaving] = useState(false);

  const fetchLoan = useCallback(async () => {
    setIsLoading(true);
    setError("");
    try {
      const result = await getLoan(id);
      setLoan(result);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't load this loan."));
    } finally {
      setIsLoading(false);
    }
  }, [id]);

  useEffect(() => {
    fetchLoan();
  }, [fetchLoan]);

  function openRepay() {
    setRepayForm({ amount: "", payment_method: "cash", payment_date: "", reference: "", notes: "" });
    setRepayError("");
    setIsRepayOpen(true);
  }

  async function handleRepay() {
    setRepayError("");
    if (!repayForm.amount || Number(repayForm.amount) <= 0) {
      setRepayError("Enter an amount greater than zero.");
      return;
    }
    setIsSaving(true);
    try {
      await repayLoan(id, { ...repayForm, payment_date: repayForm.payment_date || undefined });
      showToast("Repayment recorded.");
      setIsRepayOpen(false);
      fetchLoan();
    } catch (err) {
      const fieldErrors = getApiFieldErrors(err);
      setRepayError(
        fieldErrors ? Object.values(fieldErrors).flat().join(" ") : getApiErrorMessage(err, "Couldn't record this repayment.")
      );
    } finally {
      setIsSaving(false);
    }
  }

  if (isLoading) return <div className="khata-page"><div className="khata-page__skeleton-row" /></div>;
  if (error) return <div className="khata-page"><p className="khata-page__error">{error}</p></div>;
  if (!loan) return null;

  return (
    <div className="khata-page">
      <p style={{ marginBottom: 12 }}>
        <Link to="/khata/loans">&larr; Back to Loans</Link>
      </p>

      <div className="khata-page__header">
        <div>
          <h1 className="khata-page__title">
            {loan.loan_number} — {loan.counterparty_name}
          </h1>
          <p className="khata-page__subtitle">
            {loan.direction === "lend" ? "Money We Lent (Receivable)" : "Money We Borrowed (Payable)"}
            {" · "}
            <StatusBadge variant={STATUS_VARIANT[loan.status] || "neutral"}>{statusLabel(loan.status)}</StatusBadge>
          </p>
        </div>
        <div style={{ display: "flex", gap: 10 }}>
          <button type="button" className="btn btn--secondary" onClick={() => window.print()}>
            Print Statement
          </button>
          {canRepay && loan.status !== "fully_repaid" && loan.status !== "cancelled" && (
            <button type="button" className="btn btn--primary" onClick={openRepay}>
              Record Repayment
            </button>
          )}
        </div>
      </div>

      <div className="khata-page__summary-strip">
        <div className="khata-page__summary-item">
          <span className="khata-page__summary-label">Original Amount</span>
          <span className="khata-page__summary-value">{formatCurrency(loan.principal_amount)}</span>
        </div>
        {Number(loan.total_interest_amount) > 0 && (
          <div className="khata-page__summary-item">
            <span className="khata-page__summary-label">Interest</span>
            <span className="khata-page__summary-value">{formatCurrency(loan.total_interest_amount)}</span>
          </div>
        )}
        <div className="khata-page__summary-item">
          <span className="khata-page__summary-label">Repaid</span>
          <span className="khata-page__summary-value">{formatCurrency(loan.total_repaid)}</span>
        </div>
        <div className="khata-page__summary-item">
          <span className="khata-page__summary-label">Outstanding</span>
          <span className="khata-page__summary-value">{formatCurrency(loan.outstanding_amount)}</span>
        </div>
      </div>

      <div className="khata-page__card">
        <h2 style={{ marginTop: 0 }}>Loan Details</h2>
        <div className="form-grid">
          <div className="form-field"><label className="form-field__label">Loan Date</label><span>{formatDate(loan.loan_date)}</span></div>
          <div className="form-field"><label className="form-field__label">Due Date</label><span>{loan.due_date ? formatDate(loan.due_date) : "—"}</span></div>
          <div className="form-field"><label className="form-field__label">Purpose</label><span>{loan.purpose || "—"}</span></div>
          <div className="form-field"><label className="form-field__label">Phone</label><span>{loan.counterparty_phone || "—"}</span></div>
          <div className="form-field form-field--span-2"><label className="form-field__label">Notes</label><span>{loan.notes || "—"}</span></div>
        </div>
      </div>

      <div className="khata-page__card">
        <h2 style={{ marginTop: 0 }}>History</h2>
        <div className="khata-page__table-wrap">
          <table className="khata-table">
            <thead>
              <tr><th>Date</th><th>Type</th><th>Amount</th><th>Method</th><th>Reference</th><th></th></tr>
            </thead>
            <tbody>
              <tr>
                <td>{formatDate(loan.loan_date)}</td>
                <td>{loan.direction === "lend" ? "Loan Given" : "Loan Taken"}</td>
                <td>{formatCurrency(loan.principal_amount)}</td>
                <td>—</td>
                <td>{loan.reference || "—"}</td>
                <td></td>
              </tr>
              {loan.repayments
                .filter((r) => !r.is_cancelled)
                .map((repayment) => (
                  <tr key={repayment.id}>
                    <td>{formatDate(repayment.payment_date)}</td>
                    <td>Repayment</td>
                    <td>{formatCurrency(repayment.amount)}</td>
                    <td>{repayment.payment_method}</td>
                    <td>{repayment.reference || "—"}</td>
                    <td>
                      <Link to={`/khata/receipts/loan-repayment/${repayment.id}`} className="btn btn--sm btn--secondary">
                        Receipt
                      </Link>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      </div>

      <Modal
        open={isRepayOpen}
        title="Record Repayment"
        onClose={() => setIsRepayOpen(false)}
        footer={
          <>
            <button type="button" className="btn btn--secondary" onClick={() => setIsRepayOpen(false)}>
              Cancel
            </button>
            <button type="button" className="btn btn--primary" disabled={isSaving} onClick={handleRepay}>
              {isSaving ? "Saving…" : "Save Repayment"}
            </button>
          </>
        }
      >
        <p style={{ marginTop: 0, color: "var(--text-secondary)", fontSize: 13 }}>
          Outstanding: <strong>{formatCurrency(loan.outstanding_amount)}</strong>
        </p>
        <div className="form-grid">
          <div className="form-field">
            <label className="form-field__label">Amount</label>
            <input type="number" min="0.01" step="0.01" className="form-input" value={repayForm.amount} onChange={(event) => setRepayForm({ ...repayForm, amount: event.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-field__label">Payment Method</label>
            <select className="form-select" value={repayForm.payment_method} onChange={(event) => setRepayForm({ ...repayForm, payment_method: event.target.value })}>
              <option value="cash">Cash</option>
              <option value="bank_transfer">Bank Transfer</option>
              <option value="cheque">Cheque</option>
              <option value="online_transfer">Online Transfer</option>
              <option value="other">Other</option>
            </select>
          </div>
          <div className="form-field">
            <label className="form-field__label">Date</label>
            <input type="date" className="form-input" value={repayForm.payment_date} onChange={(event) => setRepayForm({ ...repayForm, payment_date: event.target.value })} />
          </div>
          <div className="form-field">
            <label className="form-field__label">Reference</label>
            <input type="text" className="form-input" value={repayForm.reference} onChange={(event) => setRepayForm({ ...repayForm, reference: event.target.value })} />
          </div>
        </div>
        {repayError && <p className="form-field__error" style={{ marginTop: 10 }}>{repayError}</p>}
      </Modal>
    </div>
  );
}
