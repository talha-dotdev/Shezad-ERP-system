import { useState } from "react";
import Modal from "../../components/common/Modal.jsx";
import { createItem } from "../../api/inventoryService.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import "./QuickAddItemModal.css";

const UNIT_OPTIONS = [
  { value: "pcs", label: "Pieces" },
  { value: "kg", label: "Kilogram" },
  { value: "ton", label: "Ton" },
  { value: "litre", label: "Litre" },
  { value: "meter", label: "Meter" },
  { value: "box", label: "Box" },
  { value: "bag", label: "Bag" },
];

const EMPTY_FORM = { name: "", category: "", unit: "pcs" };

/**
 * Pre-handover fix (Problem 2 — "Add missing inventory item directly
 * from Purchase"). A compact version of ItemFormPage's create flow —
 * reuses the exact same POST /inventory/items/ endpoint and Item model
 * (apps.inventory.serializers.ItemDetailSerializer, where `name` is the
 * only genuinely required field; everything else defaults sensibly), so
 * there is no second/competing item-creation path. Deliberately limited
 * to name/category/unit — the fields the doc calls "minimum fields" —
 * rather than the full ItemFormPage form (pricing, stock levels, ...),
 * since the whole point is not making the person leave the purchase
 * they're in the middle of; those extra fields can always be filled in
 * later from the Items page.
 *
 * On success, calls onCreated(item) and closes itself — the caller
 * (PurchaseFormPage) is responsible for adding the new item to the
 * purchase's item list and selecting it, and for re-fetching the
 * items dropdown so the new item shows up there too. Creating the item
 * here does NOT create any stock — see the module docstring's "Do NOT
 * accidentally create stock twice" — that still only happens when the
 * purchase itself reaches its existing receiving step.
 */
export default function QuickAddItemModal({ open, categories, onClose, onCreated }) {
  const [form, setForm] = useState(EMPTY_FORM);
  const [error, setError] = useState("");
  const [isSaving, setIsSaving] = useState(false);

  function updateField(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  function handleClose() {
    setForm(EMPTY_FORM);
    setError("");
    onClose();
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (!form.name.trim()) {
      setError("Item name is required.");
      return;
    }
    setError("");
    setIsSaving(true);
    try {
      const created = await createItem({
        name: form.name.trim(),
        category: form.category || null,
        unit: form.unit,
      });
      setForm(EMPTY_FORM);
      onCreated(created);
    } catch (err) {
      setError(getApiErrorMessage(err, "Couldn't create this item."));
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <Modal open={open} title="Add New Item" onClose={handleClose} width="440px">
      <form className="quick-add-item-modal" onSubmit={handleSubmit} noValidate>
        <div className="quick-add-item-modal__field">
          <label className="quick-add-item-modal__label" htmlFor="quick-add-item-name">
            Item name
          </label>
          <input
            id="quick-add-item-name"
            className="quick-add-item-modal__input"
            value={form.name}
            onChange={(event) => updateField("name", event.target.value)}
            disabled={isSaving}
            autoFocus
          />
        </div>

        <div className="quick-add-item-modal__field">
          <label className="quick-add-item-modal__label" htmlFor="quick-add-item-category">
            Category
          </label>
          <select
            id="quick-add-item-category"
            className="quick-add-item-modal__input"
            value={form.category}
            onChange={(event) => updateField("category", event.target.value)}
            disabled={isSaving}
          >
            <option value="">No category</option>
            {categories.map((option) => (
              <option key={option.id} value={option.id}>{option.name}</option>
            ))}
          </select>
        </div>

        <div className="quick-add-item-modal__field">
          <label className="quick-add-item-modal__label" htmlFor="quick-add-item-unit">
            Unit of measurement
          </label>
          <select
            id="quick-add-item-unit"
            className="quick-add-item-modal__input"
            value={form.unit}
            onChange={(event) => updateField("unit", event.target.value)}
            disabled={isSaving}
          >
            {UNIT_OPTIONS.map((opt) => (
              <option key={opt.value} value={opt.value}>{opt.label}</option>
            ))}
          </select>
        </div>

        <p className="quick-add-item-modal__hint">
          Pricing and stock-level details can be filled in later from the Items page. This
          only creates the item — it doesn't add any stock.
        </p>

        {error && <p className="quick-add-item-modal__error">{error}</p>}

        <div className="quick-add-item-modal__actions">
          <button type="button" className="btn btn--secondary" onClick={handleClose} disabled={isSaving}>
            Cancel
          </button>
          <button type="submit" className="btn btn--primary" disabled={isSaving}>
            {isSaving ? "Creating..." : "Create & Select"}
          </button>
        </div>
      </form>
    </Modal>
  );
}
