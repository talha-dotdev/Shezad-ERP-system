import { useEffect, useState } from "react";
import Modal from "../../../components/common/Modal.jsx";
import { formatCurrency } from "../../../utils/formatCurrency.js";
import "./EmployeeDialogs.css";

const TODAY = () => new Date().toISOString().slice(0, 10);

const PAYMENT_METHOD_OPTIONS = [
  { value: "cash", label: "Cash" },
  { value: "bank_transfer", label: "Bank Transfer" },
  { value: "cheque", label: "Cheque" },
  { value: "online", label: "Online Transfer" },
  { value: "other", label: "Other" },
];

const ENTRY_TYPE_OPTIONS = [
  { value: "salary_payment", label: "Salary / Wage Payment", hasGross: true },
  { value: "other_payment", label: "Other Payment", hasGross: true },
  { value: "fine", label: "Fine", hasGross: false },
  { value: "deduction", label: "Deduction", hasGross: false },
];

const RATE_FIELD_BY_FREQUENCY = {
  daily: "daily_rate",
  weekly: "weekly_rate",
  monthly: "monthly_salary",
  custom: "custom_payment_amount",
};

function toNumber(value) {
  const n = Number(value);
  return Number.isFinite(n) ? n : 0;
}

/**
 * @param employee - the full employee record (for the suggested rate and
 *   outstanding_advance_total)
 */
export default function RecordPaymentDialog({ open, employee, onSubmit, onClose, isSubmitting, error }) {
  const [entryType, setEntryType] = useState("salary_payment");
  const [grossAmount, setGrossAmount] = useState("0");
  const [advanceSettlement, setAdvanceSettlement] = useState("0");
  // The amount actually paid out (reduces Current Balance). Always
  // entered directly — NEVER silently derived from Gross Amount. This
  // is the fix for the balance double-counting bug: previously this
  // value only existed as an optional "override" of an auto-computed
  // (gross - advance settlement) figure, with no visible input to set
  // it, so every plain payment sent gross_amount == amount and
  // re-recognized earnings that had often already been posted via a
  // separate Earning entry.
  const [netAmountInput, setNetAmountInput] = useState("");
  const [method, setMethod] = useState("cash");
  const [paymentDate, setPaymentDate] = useState(TODAY());
  const [periodLabel, setPeriodLabel] = useState("");
  const [reference, setReference] = useState("");
  const [notes, setNotes] = useState("");
  const [localError, setLocalError] = useState("");

  const outstandingAdvance = toNumber(employee?.outstanding_advance_total);
  const suggestedRateField = RATE_FIELD_BY_FREQUENCY[employee?.payment_frequency];
  const suggestedRate = suggestedRateField ? employee?.[suggestedRateField] : null;
  const entryConfig = ENTRY_TYPE_OPTIONS.find((opt) => opt.value === entryType) || ENTRY_TYPE_OPTIONS[0];

  useEffect(() => {
    if (open) {
      setEntryType("salary_payment");
      // Gross Amount defaults to 0 — "this payment recognizes no new
      // earnings" is the correct default for the common case (paying
      // out wages that were already recorded via a separate Earning
      // entry). Only raise it above 0 for the deliberate single-step
      // "recognize this period's wage AND pay it in one action"
      // workflow (a business that never uses a separate Earning entry).
      setGrossAmount("0");
      setAdvanceSettlement("0");
      setNetAmountInput("");
      setMethod("cash");
      setPaymentDate(TODAY());
      setPeriodLabel("");
      setReference("");
      setNotes("");
      setLocalError("");
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, employee?.id]);

  const netAmount = entryConfig.hasGross ? netAmountInput : grossAmount;
  // Informational only — never auto-applied to netAmountInput. Lets the
  // combined "recognize new gross earnings, minus an advance being
  // settled" workflow stay a single click away (see
  // handleUseGrossMinusAdvance) without silently forcing that
  // computation onto every plain payment, which was the root of the
  // balance double-counting bug.
  const grossMinusAdvance = Math.max(0, toNumber(grossAmount) - toNumber(advanceSettlement));

  function handleUseGrossMinusAdvance() {
    setNetAmountInput(String(grossMinusAdvance));
  }

  function handleSettleFullAdvance() {
    setAdvanceSettlement(String(Math.min(outstandingAdvance, toNumber(grossAmount) || outstandingAdvance)));
  }

  function handleUseSuggestedAmount() {
    if (suggestedRate) setNetAmountInput(String(suggestedRate));
  }

  function handleSubmit() {
    const finalNet = entryConfig.hasGross ? toNumber(netAmountInput) : toNumber(grossAmount);
    if (!finalNet || finalNet <= 0) {
      setLocalError(entryConfig.hasGross ? "Enter the amount actually paid." : "Amount must be greater than zero.");
      return;
    }
    if (entryConfig.hasGross && toNumber(advanceSettlement) > outstandingAdvance) {
      setLocalError(`Advance deduction can't exceed the outstanding advance of ${formatCurrency(outstandingAdvance)}.`);
      return;
    }
    setLocalError("");
    onSubmit({
      entry_type: entryType,
      amount: String(finalNet),
      gross_amount: entryConfig.hasGross ? String(toNumber(grossAmount)) : "0",
      advance_settlement_amount: entryConfig.hasGross ? String(toNumber(advanceSettlement)) : "0",
      payment_method: method,
      transaction_date: paymentDate,
      period_label: periodLabel,
      reference,
      notes,
    });
  }

  return (
    <Modal
      open={open}
      title={employee ? `Record Payment — ${employee.full_name}` : "Record Payment"}
      onClose={onClose}
      width="480px"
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
      {(localError || error) && <p className="employee-dialog__error">{localError || error}</p>}

      <div className="form-field">
        <label htmlFor="payment-entry-type">Payment Type</label>
        <select
          id="payment-entry-type"
          className="form-select"
          value={entryType}
          onChange={(e) => {
            setEntryType(e.target.value);
            setNetAmountInput("");
          }}
        >
          {ENTRY_TYPE_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>

      {entryConfig.hasGross ? (
        <>
          <div className="form-field">
            <label htmlFor="payment-net-amount">Amount Paid</label>
            <div style={{ display: "flex", gap: "8px" }}>
              <input
                id="payment-net-amount"
                type="number"
                min="0.01"
                step="0.01"
                className="form-input"
                placeholder="0.00"
                value={netAmountInput}
                onChange={(e) => setNetAmountInput(e.target.value)}
                autoFocus
              />
              {suggestedRate ? (
                <button type="button" className="btn btn--secondary btn--sm" onClick={handleUseSuggestedAmount}>
                  Use {formatCurrency(suggestedRate)}
                </button>
              ) : null}
              {toNumber(grossAmount) > 0 ? (
                <button type="button" className="btn btn--secondary btn--sm" onClick={handleUseGrossMinusAdvance}>
                  Use Gross − Advance ({formatCurrency(grossMinusAdvance)})
                </button>
              ) : null}
            </div>
            <p className="employee-dialog__hint">The actual cash handed to the employee. Reduces Current Balance.</p>
          </div>

          <div className="employee-dialog__grid">
            <div className="form-field">
              <label htmlFor="payment-gross">Gross Amount (optional)</label>
              <input
                id="payment-gross"
                type="number"
                min="0"
                step="0.01"
                className="form-input"
                value={grossAmount}
                onChange={(e) => setGrossAmount(e.target.value)}
              />
              <p className="employee-dialog__hint">
                Only set this above 0 if this payment ALSO recognizes new earnings that weren't already recorded as
                a separate Earning — leave at 0 when simply paying out an already-recorded balance.
              </p>
            </div>
            <div className="form-field">
              <label htmlFor="payment-period">Period</label>
              <input
                id="payment-period"
                type="text"
                className="form-input"
                placeholder="e.g. August 2026"
                value={periodLabel}
                onChange={(e) => setPeriodLabel(e.target.value)}
              />
            </div>
          </div>

          {outstandingAdvance > 0 && (
            <div className="form-field">
              <label htmlFor="payment-advance-settlement">
                Advance Deduction (outstanding: {formatCurrency(outstandingAdvance)})
              </label>
              <div style={{ display: "flex", gap: "8px" }}>
                <input
                  id="payment-advance-settlement"
                  type="number"
                  min="0"
                  step="0.01"
                  className="form-input"
                  value={advanceSettlement}
                  onChange={(e) => setAdvanceSettlement(e.target.value)}
                />
                <button type="button" className="btn btn--secondary btn--sm" onClick={handleSettleFullAdvance}>
                  Settle Full
                </button>
              </div>
              <p className="employee-dialog__hint">
                Only applies against Gross Amount above — leave at 0 if Gross Amount is 0.
              </p>
            </div>
          )}

          <div className="employee-dialog__summary">
            <div className="employee-dialog__summary-row">
              <span>Gross Amount (new earnings recognized)</span>
              <span>{formatCurrency(toNumber(grossAmount))}</span>
            </div>
            <div className="employee-dialog__summary-row employee-dialog__summary-row--negative">
              <span>Amount Paid</span>
              <span>-{formatCurrency(toNumber(netAmount))}</span>
            </div>
            <div className="employee-dialog__summary-row employee-dialog__summary-row--total">
              <span>Balance Change</span>
              <span>{formatCurrency(toNumber(grossAmount) - toNumber(netAmount))}</span>
            </div>
          </div>
        </>
      ) : (
        <div className="form-field">
          <label htmlFor="payment-amount">Amount</label>
          <input
            id="payment-amount"
            type="number"
            min="0.01"
            step="0.01"
            className="form-input"
            value={grossAmount}
            onChange={(e) => setGrossAmount(e.target.value)}
            autoFocus
          />
        </div>
      )}

      <div className="employee-dialog__grid">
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
        <label htmlFor="payment-reference">Reference</label>
        <input
          id="payment-reference"
          type="text"
          className="form-input"
          value={reference}
          onChange={(e) => setReference(e.target.value)}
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
