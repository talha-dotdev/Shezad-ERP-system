import { useEffect, useState } from "react";
import Modal from "../../../components/common/Modal.jsx";
import { formatCurrency } from "../../../utils/formatCurrency.js";
import "./SalesDialogs.css";

const TODAY = () => new Date().toISOString().slice(0, 10);

const PAYMENT_METHOD_OPTIONS = [
  { value: "cash", label: "Cash" },
  { value: "bank_transfer", label: "Bank Transfer" },
  { value: "cheque", label: "Cheque" },
  { value: "card", label: "Card" },
  { value: "other", label: "Other" },
];

export default function PaymentDialog({ open, amountDue, onSubmit, onClose, isSubmitting, error }) {
  const [amount, setAmount] = useState("");
  const [method, setMethod] = useState("cash");
  const [paymentDate, setPaymentDate] = useState(TODAY());
  const [referenceNumber, setReferenceNumber] = useState("");
  const [notes, setNotes] = useState("");
  const [localError, setLocalError] = useState("");

  useEffect(() => {
    if (open) {
      setAmount(amountDue && Number(amountDue) > 0 ? String(amountDue) : "");
      setMethod("cash");
      setPaymentDate(TODAY());
      setReferenceNumber("");
      setNotes("");
      setLocalError("");
    }
  }, [open, amountDue]);

  function handleSubmit() {
    if (!amount || Number(amount) <= 0) {
      setLocalError("Enter an amount greater than zero.");
      return;
    }
    // Per user request — a payment must never exceed what's still owed.
    // The backend (apps.sales.services.record_payment) enforces this
    // too and is the real source of truth; this is just an instant,
    // in-the-moment check so the person doesn't have to submit first to
    // find out.
    if (amountDue != null && Number(amount) > Number(amountDue)) {
      setLocalError(
        `This is more than the outstanding balance (${formatCurrency(amountDue)}). Enter an amount up to that.`
      );
      return;
    }
    setLocalError("");
    onSubmit({
      amount,
      payment_method: method,
      payment_date: paymentDate,
      reference_number: referenceNumber,
      notes,
    });
  }

  return (
    <Modal
      open={open}
      title="Record Payment"
      onClose={onClose}
      width="440px"
      footer={
        <>
          <button type="button" className="btn btn--secondary" onClick={onClose}>
            Cancel
          </button>
          <button type="button" className="btn btn--primary" onClick={handleSubmit} disabled={isSubmitting}>
            {isSubmitting ? "Recording..." : "Record Payment"}
          </button>
        </>
      }
    >
      {(localError || error) && <p className="sales-dialog__error">{localError || error}</p>}

      <div className="form-field">
        <label htmlFor="payment-amount">Amount</label>
        <input
          id="payment-amount"
          type="number"
          min="0.01"
          max={amountDue != null ? amountDue : undefined}
          step="0.01"
          className="form-input"
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
          autoFocus
        />
        {amountDue != null && (
          <p className="sales-dialog__hint">Outstanding balance: {formatCurrency(amountDue)}</p>
        )}
      </div>

      <div className="sales-dialog__grid">
        <div className="form-field">
          <label htmlFor="payment-method">Method</label>
          <select id="payment-method" className="form-select" value={method} onChange={(e) => setMethod(e.target.value)}>
            {PAYMENT_METHOD_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>
        <div className="form-field">
          <label htmlFor="payment-date">Date</label>
          <input
            id="payment-date"
            type="date"
            className="form-input"
            value={paymentDate}
            onChange={(e) => setPaymentDate(e.target.value)}
          />
        </div>
      </div>

      <div className="form-field">
        <label htmlFor="payment-reference">Reference Number</label>
        <input
          id="payment-reference"
          type="text"
          className="form-input"
          value={referenceNumber}
          onChange={(e) => setReferenceNumber(e.target.value)}
          placeholder="Cheque #, transaction ID, etc."
        />
      </div>

      <div className="form-field">
        <label htmlFor="payment-notes">Notes</label>
        <textarea
          id="payment-notes"
          className="form-textarea"
          rows={2}
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
        />
      </div>
    </Modal>
  );
}
