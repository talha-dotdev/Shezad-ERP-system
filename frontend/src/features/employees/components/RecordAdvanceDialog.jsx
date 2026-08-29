import { useEffect, useState } from "react";
import Modal from "../../../components/common/Modal.jsx";
import "./EmployeeDialogs.css";

const TODAY = () => new Date().toISOString().slice(0, 10);

const PAYMENT_METHOD_OPTIONS = [
  { value: "cash", label: "Cash" },
  { value: "bank_transfer", label: "Bank Transfer" },
  { value: "cheque", label: "Cheque" },
  { value: "online", label: "Online Transfer" },
  { value: "other", label: "Other" },
];

export default function RecordAdvanceDialog({ open, employeeName, onSubmit, onClose, isSubmitting, error }) {
  const [amount, setAmount] = useState("");
  const [method, setMethod] = useState("cash");
  const [advanceDate, setAdvanceDate] = useState(TODAY());
  const [reference, setReference] = useState("");
  const [notes, setNotes] = useState("");
  const [localError, setLocalError] = useState("");

  useEffect(() => {
    if (open) {
      setAmount("");
      setMethod("cash");
      setAdvanceDate(TODAY());
      setReference("");
      setNotes("");
      setLocalError("");
    }
  }, [open]);

  function handleSubmit() {
    if (!amount || Number(amount) <= 0) {
      setLocalError("Enter an amount greater than zero.");
      return;
    }
    setLocalError("");
    onSubmit({
      amount,
      payment_method: method,
      advance_date: advanceDate,
      reference,
      notes,
    });
  }

  return (
    <Modal
      open={open}
      title={employeeName ? `Record Advance — ${employeeName}` : "Record Advance"}
      onClose={onClose}
      width="440px"
      footer={
        <>
          <button type="button" className="btn btn--secondary" onClick={onClose}>
            Cancel
          </button>
          <button type="button" className="btn btn--primary" onClick={handleSubmit} disabled={isSubmitting}>
            {isSubmitting ? "Recording..." : "Record Advance"}
          </button>
        </>
      }
    >
      {(localError || error) && <p className="employee-dialog__error">{localError || error}</p>}
      <p className="employee-dialog__hint">
        This cash leaves the business now and stays on the employee's Khata as an outstanding advance until
        settled against a future payment.
      </p>

      <div className="form-field">
        <label htmlFor="advance-amount">Amount</label>
        <input
          id="advance-amount"
          type="number"
          min="0.01"
          step="0.01"
          className="form-input"
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
          autoFocus
        />
      </div>

      <div className="employee-dialog__grid">
        <div className="form-field">
          <label htmlFor="advance-method">Method</label>
          <select id="advance-method" className="form-select" value={method} onChange={(e) => setMethod(e.target.value)}>
            {PAYMENT_METHOD_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>
        <div className="form-field">
          <label htmlFor="advance-date">Date</label>
          <input
            id="advance-date"
            type="date"
            className="form-input"
            value={advanceDate}
            onChange={(e) => setAdvanceDate(e.target.value)}
          />
        </div>
      </div>

      <div className="form-field">
        <label htmlFor="advance-reference">Reference</label>
        <input
          id="advance-reference"
          type="text"
          className="form-input"
          value={reference}
          onChange={(e) => setReference(e.target.value)}
          placeholder="Cheque #, transaction ID, etc."
        />
      </div>

      <div className="form-field">
        <label htmlFor="advance-notes">Notes</label>
        <textarea
          id="advance-notes"
          className="form-textarea"
          rows={2}
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
        />
      </div>
    </Modal>
  );
}
