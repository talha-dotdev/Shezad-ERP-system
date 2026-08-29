import { useEffect, useState } from "react";
import Modal from "../../../components/common/Modal.jsx";
import { formatCurrency } from "../../../utils/formatCurrency.js";
import "./SalesDialogs.css";

const PAYMENT_METHOD_OPTIONS = [
  { value: "cash", label: "Cash" },
  { value: "bank_transfer", label: "Bank Transfer" },
  { value: "cheque", label: "Cheque" },
  { value: "card", label: "Card" },
  { value: "other", label: "Other" },
];

/**
 * The one dialog for SalesReturnViewSet's `process` action — the step
 * that actually moves stock and, optionally, money. `fullValue` (sum of
 * quantity_returned x rate across the return's lines) is the suggested
 * starting refund; the amount is freely editable down for a deduction
 * (transport charges, restocking fee, etc.), with a note explaining why.
 * The bill photo is asked for but never required — Problem 2's fix is a
 * deterrent against fraudulent returns, not a hard gate.
 */
export default function ProcessReturnDialog({
  open,
  fullValue,
  warehouses,
  defaultWarehouseId,
  maxRefundable,
  onSubmit,
  onClose,
  isSubmitting,
  error,
}) {
  const [warehouse, setWarehouse] = useState(defaultWarehouseId || "");
  const [wantsRefund, setWantsRefund] = useState(true);
  const [refundAmount, setRefundAmount] = useState("");
  const [refundMethod, setRefundMethod] = useState("cash");
  const [deductionNotes, setDeductionNotes] = useState("");
  const [billPhoto, setBillPhoto] = useState(null);
  const [localError, setLocalError] = useState("");

  useEffect(() => {
    if (open) {
      setWarehouse(defaultWarehouseId || "");
      setWantsRefund(true);
      setRefundAmount(fullValue > 0 ? String(fullValue) : "");
      setRefundMethod("cash");
      setDeductionNotes("");
      setBillPhoto(null);
      setLocalError("");
    }
  }, [open, defaultWarehouseId, fullValue]);

  const deduction = wantsRefund ? Math.max(0, fullValue - (Number(refundAmount) || 0)) : fullValue;

  function handleSubmit() {
    if (wantsRefund) {
      const amount = Number(refundAmount) || 0;
      if (amount > 0 && maxRefundable != null && amount > maxRefundable) {
        setLocalError(
          `Cannot refund ${formatCurrency(amount)}: only ${formatCurrency(maxRefundable)} has actually been collected on this sale.`
        );
        return;
      }
    }
    setLocalError("");
    onSubmit({
      warehouse: warehouse || undefined,
      refund_amount: wantsRefund ? refundAmount || "0" : "0",
      refund_method: wantsRefund ? refundMethod : undefined,
      deduction_amount: String(deduction),
      deduction_notes: deductionNotes,
      billPhoto,
    });
  }

  return (
    <Modal
      open={open}
      title="Process Return"
      onClose={onClose}
      footer={
        <>
          <button type="button" className="btn btn--secondary" onClick={onClose}>
            Cancel
          </button>
          <button type="button" className="btn btn--primary" onClick={handleSubmit} disabled={isSubmitting}>
            {isSubmitting ? "Processing..." : "Process Return"}
          </button>
        </>
      }
    >
      {(localError || error) && <p className="sales-dialog__error">{localError || error}</p>}

      <p className="sales-dialog__empty" style={{ marginBottom: "12px" }}>
        This is the step that actually returns stock to inventory. Full value of the returned items:{" "}
        <strong>{formatCurrency(fullValue)}</strong>.
      </p>

      <div className="form-field">
        <label htmlFor="process-warehouse">Warehouse (goods going back into)</label>
        <select
          id="process-warehouse"
          className="form-select"
          value={warehouse}
          onChange={(e) => setWarehouse(e.target.value)}
        >
          {warehouses.map((w) => (
            <option key={w.id} value={w.id}>
              {w.name}
            </option>
          ))}
        </select>
      </div>

      <div className="sales-dialog__grid" style={{ marginTop: "14px" }}>
        <div className="sales-order-form-page__customer-type">
          <button
            type="button"
            className={`sales-order-form-page__customer-type-btn${wantsRefund ? " sales-order-form-page__customer-type-btn--active" : ""}`}
            onClick={() => setWantsRefund(true)}
          >
            Cash Refund
          </button>
          <button
            type="button"
            className={`sales-order-form-page__customer-type-btn${!wantsRefund ? " sales-order-form-page__customer-type-btn--active" : ""}`}
            onClick={() => setWantsRefund(false)}
          >
            No Refund (Exchange/Credit)
          </button>
        </div>
      </div>

      {wantsRefund && (
        <>
          <div className="sales-dialog__grid">
            <div className="form-field">
              <label htmlFor="refund-amount">Amount to Refund</label>
              <input
                id="refund-amount"
                type="number"
                min="0"
                max={fullValue || undefined}
                step="0.01"
                className="form-input"
                value={refundAmount}
                onChange={(e) => setRefundAmount(e.target.value)}
              />
            </div>
            <div className="form-field">
              <label htmlFor="refund-method">Refund Method</label>
              <select
                id="refund-method"
                className="form-select"
                value={refundMethod}
                onChange={(e) => setRefundMethod(e.target.value)}
              >
                {PAYMENT_METHOD_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
          </div>
          {deduction > 0 && (
            <p className="sales-dialog__empty" style={{ marginBottom: "10px" }}>
              {formatCurrency(deduction)} will be kept as compensation (e.g. transport charges) — explain why below.
            </p>
          )}
        </>
      )}

      <div className="form-field">
        <label htmlFor="deduction-notes">{wantsRefund ? "Deduction Reason (if any)" : "Notes"}</label>
        <textarea
          id="deduction-notes"
          className="form-textarea"
          rows={2}
          placeholder={wantsRefund ? "e.g. Transport charges not refundable" : "e.g. Exchanged for another item"}
          value={deductionNotes}
          onChange={(e) => setDeductionNotes(e.target.value)}
        />
      </div>

      <div className="form-field">
        <label htmlFor="bill-photo">Bill Photo (optional — helps prevent fraudulent returns)</label>
        <input
          id="bill-photo"
          type="file"
          accept="image/*,.pdf"
          className="form-input"
          onChange={(e) => setBillPhoto(e.target.files?.[0] || null)}
        />
      </div>
    </Modal>
  );
}
