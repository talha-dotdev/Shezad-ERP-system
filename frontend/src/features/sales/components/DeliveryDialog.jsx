import { useEffect, useState } from "react";
import Modal from "../../../components/common/Modal.jsx";
import "./SalesDialogs.css";

const TODAY = () => new Date().toISOString().slice(0, 10);

/**
 * Only shows lines with something left to deliver (remaining_to_deliver
 * > 0) — matches the backend's own over-delivery rejection in
 * apps.sales.services.record_delivery, just surfaced before the round
 * trip instead of after.
 */
export default function DeliveryDialog({ open, saleItems, warehouses, defaultWarehouseId, onSubmit, onClose, isSubmitting, error }) {
  const deliverableItems = (saleItems || []).filter((line) => Number(line.remaining_to_deliver) > 0);

  const [warehouse, setWarehouse] = useState(defaultWarehouseId || "");
  const [deliveryDate, setDeliveryDate] = useState(TODAY());
  const [notes, setNotes] = useState("");
  const [quantities, setQuantities] = useState({});
  const [localError, setLocalError] = useState("");

  useEffect(() => {
    if (open) {
      setWarehouse(defaultWarehouseId || "");
      setDeliveryDate(TODAY());
      setNotes("");
      setQuantities({});
      setLocalError("");
    }
  }, [open, defaultWarehouseId]);

  function handleSubmit() {
    const items = deliverableItems
      .filter((line) => Number(quantities[line.id]) > 0)
      .map((line) => ({ sales_item: line.id, quantity: quantities[line.id] }));

    if (items.length === 0) {
      setLocalError("Enter a quantity for at least one item.");
      return;
    }
    setLocalError("");
    onSubmit({
      warehouse: warehouse || undefined,
      delivery_date: deliveryDate,
      delivery_notes: notes,
      items,
    });
  }

  return (
    <Modal
      open={open}
      title="Record Delivery"
      onClose={onClose}
      footer={
        <>
          <button type="button" className="btn btn--secondary" onClick={onClose}>
            Cancel
          </button>
          <button type="button" className="btn btn--primary" onClick={handleSubmit} disabled={isSubmitting}>
            {isSubmitting ? "Recording..." : "Record Delivery"}
          </button>
        </>
      }
    >
      {(localError || error) && <p className="sales-dialog__error">{localError || error}</p>}

      {deliverableItems.length === 0 ? (
        <p className="sales-dialog__empty">Every item on this sale has already been fully delivered.</p>
      ) : (
        <>
          <div className="sales-dialog__grid">
            <div className="form-field">
              <label htmlFor="delivery-warehouse">Warehouse</label>
              <select
                id="delivery-warehouse"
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
            <div className="form-field">
              <label htmlFor="delivery-date">Delivery Date</label>
              <input
                id="delivery-date"
                type="date"
                className="form-input"
                value={deliveryDate}
                onChange={(e) => setDeliveryDate(e.target.value)}
              />
            </div>
          </div>

          <table className="sales-dialog__table">
            <thead>
              <tr>
                <th>Item</th>
                <th>Remaining</th>
                <th>Qty to Deliver</th>
              </tr>
            </thead>
            <tbody>
              {deliverableItems.map((line) => (
                <tr key={line.id}>
                  <td>{line.item?.name}</td>
                  <td>
                    {line.remaining_to_deliver} {line.unit}
                  </td>
                  <td>
                    <input
                      type="number"
                      min="0"
                      max={line.remaining_to_deliver}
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
            <label htmlFor="delivery-notes">Notes</label>
            <textarea
              id="delivery-notes"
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
