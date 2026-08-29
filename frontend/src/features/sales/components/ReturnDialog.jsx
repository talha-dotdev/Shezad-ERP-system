import { useEffect, useState } from "react";
import Modal from "../../../components/common/Modal.jsx";
import "./SalesDialogs.css";

const TODAY = () => new Date().toISOString().slice(0, 10);

const CONDITION_OPTIONS = [
  { value: "good", label: "Good — resalable" },
  { value: "damaged", label: "Damaged" },
  { value: "defective", label: "Defective" },
  { value: "expired", label: "Expired" },
  { value: "other", label: "Other" },
];

/** Only shows lines with something left to return (remaining_to_return
 * = delivered - already returned), matching the backend's own check. */
export default function ReturnDialog({ open, saleItems, onSubmit, onClose, isSubmitting, error }) {
  const returnableItems = (saleItems || []).filter((line) => Number(line.remaining_to_return) > 0);

  const [returnDate, setReturnDate] = useState(TODAY());
  const [reason, setReason] = useState("");
  const [condition, setCondition] = useState("good");
  const [notes, setNotes] = useState("");
  const [quantities, setQuantities] = useState({});
  const [localError, setLocalError] = useState("");

  useEffect(() => {
    if (open) {
      setReturnDate(TODAY());
      setReason("");
      setCondition("good");
      setNotes("");
      setQuantities({});
      setLocalError("");
    }
  }, [open]);

  function handleSubmit() {
    const items = returnableItems
      .filter((line) => Number(quantities[line.id]) > 0)
      .map((line) => ({ sales_item: line.id, quantity: quantities[line.id], condition }));

    if (items.length === 0) {
      setLocalError("Enter a quantity for at least one item.");
      return;
    }
    setLocalError("");
    onSubmit({ return_date: returnDate, reason, condition, notes, items });
  }

  return (
    <Modal
      open={open}
      title="Request Return"
      onClose={onClose}
      footer={
        <>
          <button type="button" className="btn btn--secondary" onClick={onClose}>
            Cancel
          </button>
          <button type="button" className="btn btn--primary" onClick={handleSubmit} disabled={isSubmitting}>
            {isSubmitting ? "Requesting..." : "Request Return"}
          </button>
        </>
      }
    >
      {(localError || error) && <p className="sales-dialog__error">{localError || error}</p>}

      {returnableItems.length === 0 ? (
        <p className="sales-dialog__empty">Nothing on this sale is eligible for return yet — only delivered, not-yet-returned items are.</p>
      ) : (
        <>
          <div className="sales-dialog__grid">
            <div className="form-field">
              <label htmlFor="return-date">Return Date</label>
              <input
                id="return-date"
                type="date"
                className="form-input"
                value={returnDate}
                onChange={(e) => setReturnDate(e.target.value)}
              />
            </div>
            <div className="form-field">
              <label htmlFor="return-condition">Condition</label>
              <select
                id="return-condition"
                className="form-select"
                value={condition}
                onChange={(e) => setCondition(e.target.value)}
              >
                {CONDITION_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <table className="sales-dialog__table">
            <thead>
              <tr>
                <th>Item</th>
                <th>Eligible</th>
                <th>Qty to Return</th>
              </tr>
            </thead>
            <tbody>
              {returnableItems.map((line) => (
                <tr key={line.id}>
                  <td>{line.item?.name}</td>
                  <td>
                    {line.remaining_to_return} {line.unit}
                  </td>
                  <td>
                    <input
                      type="number"
                      min="0"
                      max={line.remaining_to_return}
                      step="0.001"
                      className="form-input"
                      placeholder="0"
                      value={quantities[line.id] || ""}
                      onChange={(e) => setQuantities({ ...quantities, [line.id]: e.target.value })}
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          <div className="form-field">
            <label htmlFor="return-reason">Reason</label>
            <textarea
              id="return-reason"
              className="form-textarea"
              rows={2}
              value={reason}
              onChange={(e) => setReason(e.target.value)}
            />
          </div>
          <div className="form-field">
            <label htmlFor="return-notes">Notes</label>
            <textarea
              id="return-notes"
              className="form-textarea"
              rows={2}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
            />
          </div>
        </>
      )}
    </Modal>
  );
}
