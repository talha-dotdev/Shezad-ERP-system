import { useEffect, useState } from "react";
import Modal from "../../../components/common/Modal.jsx";
import "./EmployeeDialogs.css";

const TODAY = () => new Date().toISOString().slice(0, 10);

const ENTRY_TYPE_OPTIONS = [
  { value: "earning", label: "Earning (accrual)" },
  { value: "bonus", label: "Bonus" },
  { value: "overtime", label: "Overtime" },
  { value: "other_earning", label: "Other Earning" },
];

export default function RecordCreditDialog({ open, employeeName, onSubmit, onClose, isSubmitting, error }) {
  const [entryType, setEntryType] = useState("earning");
  const [amount, setAmount] = useState("");
  const [transactionDate, setTransactionDate] = useState(TODAY());
  const [periodLabel, setPeriodLabel] = useState("");
  const [notes, setNotes] = useState("");
  const [localError, setLocalError] = useState("");

  useEffect(() => {
    if (open) {
      setEntryType("earning");
      setAmount("");
      setTransactionDate(TODAY());
      setPeriodLabel("");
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
      entry_type: entryType,
      amount,
      transaction_date: transactionDate,
      period_label: periodLabel,
      notes,
    });
  }

  return (
    <Modal
      open={open}
      title={employeeName ? `Record Earning — ${employeeName}` : "Record Earning"}
      onClose={onClose}
      width="420px"
      footer={
        <>
          <button type="button" className="btn btn--secondary" onClick={onClose}>
            Cancel
          </button>
          <button type="button" className="btn btn--primary" onClick={handleSubmit} disabled={isSubmitting}>
            {isSubmitting ? "Recording..." : "Record"}
          </button>
        </>
      }
    >
      {(localError || error) && <p className="employee-dialog__error">{localError || error}</p>}
      <p className="employee-dialog__hint">
        Logs wages earned without paying cash yet — useful for a daily employee's day-by-day accrual, or a bonus/
        overtime amount to be included in a later payment.
      </p>

      <div className="employee-dialog__grid">
        <div className="form-field">
          <label htmlFor="credit-entry-type">Type</label>
          <select
            id="credit-entry-type"
            className="form-select"
            value={entryType}
            onChange={(e) => setEntryType(e.target.value)}
          >
            {ENTRY_TYPE_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>
                {opt.label}
              </option>
            ))}
          </select>
        </div>
        <div className="form-field">
          <label htmlFor="credit-date">Date</label>
          <input
            id="credit-date"
            type="date"
            className="form-input"
            value={transactionDate}
            onChange={(e) => setTransactionDate(e.target.value)}
          />
        </div>
      </div>

      <div className="form-field">
        <label htmlFor="credit-amount">Amount</label>
        <input
          id="credit-amount"
          type="number"
          min="0.01"
          step="0.01"
          className="form-input"
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
          autoFocus
        />
      </div>

      <div className="form-field">
        <label htmlFor="credit-period">Period (optional)</label>
        <input
          id="credit-period"
          type="text"
          className="form-input"
          placeholder="e.g. Week of Aug 4-10"
          value={periodLabel}
          onChange={(e) => setPeriodLabel(e.target.value)}
        />
      </div>

      <div className="form-field">
        <label htmlFor="credit-notes">Notes</label>
        <textarea
          id="credit-notes"
          className="form-textarea"
          rows={2}
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
        />
      </div>
    </Modal>
  );
}
