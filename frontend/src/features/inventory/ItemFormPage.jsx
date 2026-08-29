import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { createItem, getItem, updateItem } from "../../api/inventoryService.js";
import { createMaterialCategory, listMaterialCategories } from "../../api/suppliersService.js";
import { listSettings } from "../../api/settingsService.js";
import { getApiErrorMessage, getApiFieldErrors } from "../../utils/apiError.js";
import { useToast } from "../../context/ToastContext.jsx";
import useDraftAutosave from "../../hooks/useDraftAutosave.js";
import useOwnerVerifiedAction from "../../hooks/useOwnerVerifiedAction.js";
import OwnerVerificationDialog from "../../components/security/OwnerVerificationDialog.jsx";
import DraftsPanel from "../../components/drafts/DraftsPanel.jsx";
import InventoryTabs from "./InventoryTabs.jsx";
import "./ItemFormPage.css";

// Pre-handover fix — Unit-of-Measurement families. An Item's
// measurement family is fixed and determines which units it may use
// (module brief: "A WEIGHT item can move between KG, TON, and GRAM...
// The item's measurement family is fixed"). Matches
// apps.inventory.models.Item.MEASUREMENT_FAMILY_CHOICES /
// UNIT_CONVERSION_FACTORS exactly.
const FAMILY_OPTIONS = [
  { value: "weight", label: "Weight" },
  { value: "volume", label: "Volume" },
  { value: "length", label: "Length" },
  { value: "count", label: "Count" },
  { value: "other", label: "Other" },
];

const UNITS_BY_FAMILY = {
  weight: [
    { value: "kg", label: "Kilogram" },
    { value: "ton", label: "Ton" },
    { value: "gram", label: "Gram" },
  ],
  volume: [
    { value: "litre", label: "Litre" },
    { value: "millilitre", label: "Millilitre" },
  ],
  length: [
    { value: "meter", label: "Meter" },
    { value: "centimetre", label: "Centimetre" },
    { value: "kilometre", label: "Kilometre" },
  ],
  count: [{ value: "pcs", label: "Pieces" }],
  other: [
    { value: "box", label: "Box" },
    { value: "bag", label: "Bag" },
  ],
};

const EMPTY_FORM = {
  name: "",
  description: "",
  category: "",
  measurement_family: "count",
  unit: "pcs",
  barcode: "",
  purchase_price: "0",
  selling_price: "0",
  minimum_stock_level: "0",
  maximum_stock_level: "",
  reorder_level: "0",
  is_active: true,
};

/**
 * Client-side checks catch obvious mistakes before a round trip; the
 * server-side validators in apps/inventory/serializers.py
 * (ItemDetailSerializer) remain the source of truth — their errors are
 * shown per-field via fieldErrors regardless of what this function
 * finds. Same division of labor as SupplierFormPage's validate().
 */
function validate(form) {
  const errors = {};
  if (!form.name.trim()) errors.name = "Item name is required.";
  if (Number(form.purchase_price) < 0) errors.purchase_price = "Cannot be negative.";
  if (Number(form.selling_price) < 0) errors.selling_price = "Cannot be negative.";
  if (Number(form.minimum_stock_level) < 0) errors.minimum_stock_level = "Cannot be negative.";
  if (Number(form.reorder_level) < 0) errors.reorder_level = "Cannot be negative.";
  if (
    form.maximum_stock_level !== "" &&
    Number(form.maximum_stock_level) < Number(form.minimum_stock_level)
  ) {
    errors.maximum_stock_level = "Cannot be lower than minimum stock level.";
  }
  return errors;
}

export default function ItemFormPage() {
  const { id } = useParams();
  const isEditMode = Boolean(id);
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [form, setForm] = useState(EMPTY_FORM);
  const [itemCode, setItemCode] = useState("");
  const [categories, setCategories] = useState([]);
  const [fieldErrors, setFieldErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [isLoading, setIsLoading] = useState(isEditMode);
  const [isSaving, setIsSaving] = useState(false);
  // Pre-handover fix — Unit-of-Measurement families ("ITEM EDITING").
  // Loaded alongside the item itself in edit mode; drives both the
  // warning shown near the unit/family fields and whether handleSubmit
  // routes a unit/family change through useOwnerVerifiedAction below.
  const [hasTransactionHistory, setHasTransactionHistory] = useState(false);
  const originalUnitRef = useRef(null);
  const originalFamilyRef = useRef(null);
  const ownerVerification = useOwnerVerifiedAction();

  // Same "quick add category" pattern as SupplierFormPage — Item and
  // Supplier both point at apps.suppliers.MaterialCategory (Inventory
  // reuses it rather than defining its own category tree, see
  // apps/inventory/models.py's Item docstring), so the same inline
  // creation affordance applies here too.
  const [isAddingCategory, setIsAddingCategory] = useState(false);
  const [newCategoryName, setNewCategoryName] = useState("");
  const [newCategoryCode, setNewCategoryCode] = useState("");
  const [categoryError, setCategoryError] = useState("");
  const [isSavingCategory, setIsSavingCategory] = useState(false);

  const refreshCategories = useCallback(() => {
    return listMaterialCategories({ page_size: 100, is_active: true })
      .then((result) => setCategories(result.results || []))
      .catch(() => setCategories([]));
  }, []);

  useEffect(() => {
    refreshCategories();
  }, [refreshCategories]);

  // Settings module (Phase 4): pre-fill reorder level from the org-wide
  // "inventory.default_reorder_level" setting, but only for a brand NEW
  // item — never for an item already being edited, and only if the
  // person hasn't already typed something into the field themselves.
  // Silently no-ops if the setting isn't set or the request fails; "0"
  // (the existing hardcoded default) remains the fallback either way.
  useEffect(() => {
    if (isEditMode) return;
    let cancelled = false;
    listSettings()
      .then((items) => {
        if (cancelled) return;
        const setting = items.find((item) => item.key === "inventory.default_reorder_level");
        if (setting?.value == null) return;
        setForm((current) =>
          current.reorder_level === EMPTY_FORM.reorder_level
            ? { ...current, reorder_level: String(setting.value) }
            : current
        );
      })
      .catch(() => {
        // Non-critical — the item form works fine with the plain "0" default.
      });
    return () => {
      cancelled = true;
    };
  }, [isEditMode]);

  function updateField(field, value) {
    setForm((current) => {
      const next = { ...current, [field]: value };
      // Pre-handover fix — Unit-of-Measurement families. Changing the
      // family always resets `unit` to that family's first option, so
      // the two fields can never end up inconsistent with each other
      // (module brief: "the user must NOT be able to select [an
      // incompatible unit]").
      if (field === "measurement_family") {
        const units = UNITS_BY_FAMILY[value] || [];
        next.unit = units[0]?.value || "";
      }
      return next;
    });
    setFieldErrors((current) => {
      if (!current[field]) return current;
      const next = { ...current };
      delete next[field];
      return next;
    });
  }

  async function handleCreateCategory() {
    if (!newCategoryName.trim() || !newCategoryCode.trim()) {
      setCategoryError("Name and code are required.");
      return;
    }
    setCategoryError("");
    setIsSavingCategory(true);
    try {
      const created = await createMaterialCategory({
        name: newCategoryName.trim(),
        code: newCategoryCode.trim(),
      });
      await refreshCategories();
      updateField("category", created.id);
      setNewCategoryName("");
      setNewCategoryCode("");
      setIsAddingCategory(false);
      showToast("Category created.");
    } catch (err) {
      setCategoryError(getApiErrorMessage(err, "Couldn't create this category."));
    } finally {
      setIsSavingCategory(false);
    }
  }

  const loadItem = useCallback(async () => {
    setIsLoading(true);
    setFormError("");
    try {
      const item = await getItem(id);
      setItemCode(item.item_code || "");
      setHasTransactionHistory(Boolean(item.has_transaction_history));
      originalUnitRef.current = item.unit || "pcs";
      originalFamilyRef.current = item.measurement_family || "count";
      const loadedForm = {
        name: item.name || "",
        description: item.description || "",
        category: item.category || "",
        measurement_family: item.measurement_family || "count",
        unit: item.unit || "pcs",
        barcode: item.barcode || "",
        purchase_price: String(item.purchase_price ?? "0"),
        selling_price: String(item.selling_price ?? "0"),
        minimum_stock_level: String(item.minimum_stock_level ?? "0"),
        maximum_stock_level: item.maximum_stock_level != null ? String(item.maximum_stock_level) : "",
        reorder_level: String(item.reorder_level ?? "0"),
        is_active: item.is_active ?? true,
      };
      setForm(loadedForm);
      // Pre-handover fix (Problem 4) — see CustomerFormPage.jsx for the
      // identical pattern/reasoning.
      baselineFormRef.current = loadedForm;
    } catch (err) {
      setFormError(getApiErrorMessage(err, "Couldn't load this item."));
    } finally {
      setIsLoading(false);
    }
  }, [id]);

  useEffect(() => {
    if (isEditMode) loadItem();
  }, [isEditMode, loadItem]);

  // Pre-handover fix (Problem 4) — draft autosave for both Add/Edit
  // Item (doc explicitly lists "INVENTORY: Add/Edit Item"). See
  // CustomerFormPage.jsx for the identical baseline/dirty-check pattern
  // this mirrors. Note this only covers the Item form itself — the
  // separate "Add Opening Stock" flow (StockPage.jsx) is deliberately
  // NOT drafted, per the doc's own "DO NOT persist sensitive OTP
  // information" carve-out for that specific form (it's an
  // Owner-OTP-protected sensitive action, not a long data-entry form).
  const baselineFormRef = useRef(EMPTY_FORM);
  const draftFormType = isEditMode ? "edit_item" : "new_item";
  const isDraftDirty = useMemo(
    () => JSON.stringify(form) !== JSON.stringify(baselineFormRef.current),
    [form]
  );
  const draft = useDraftAutosave({
    module: "inventory",
    formType: draftFormType,
    recordId: isEditMode ? id : "",
    title: form.name || "New item",
    data: { form },
    isDirty: isDraftDirty,
    enabled: !isLoading,
  });

  function handleContinueDraft(pickedDraft) {
    if (pickedDraft.data?.form) setForm(pickedDraft.data.form);
    draft.resumeFrom(pickedDraft);
  }

  async function handleSubmit(event) {
    event.preventDefault();
    const errors = validate(form);
    setFieldErrors(errors);
    if (Object.keys(errors).length > 0) return;

    setFormError("");
    setIsSaving(true);
    try {
      const payload = {
        name: form.name.trim(),
        description: form.description.trim(),
        category: form.category || null,
        measurement_family: form.measurement_family,
        unit: form.unit,
        barcode: form.barcode.trim(),
        purchase_price: form.purchase_price || "0",
        selling_price: form.selling_price || "0",
        minimum_stock_level: form.minimum_stock_level || "0",
        maximum_stock_level: form.maximum_stock_level === "" ? null : form.maximum_stock_level,
        reorder_level: form.reorder_level || "0",
        is_active: form.is_active,
      };

      if (isEditMode) {
        // Pre-handover fix — Unit-of-Measurement families ("ITEM
        // EDITING"). Changing unit/measurement_family on an item that
        // already has stock/purchase/sale history requires Owner
        // verification server-side (apps.inventory.serializers.
        // ItemDetailSerializer.validate) — routed through the same
        // useOwnerVerifiedAction/OwnerVerificationDialog pair already
        // used for Purchase/Sale edit locks, so the Owner-OTP prompt
        // appears transparently instead of the save just failing.
        const changingUnitOrFamily =
          form.unit !== originalUnitRef.current || form.measurement_family !== originalFamilyRef.current;
        const performSave = (config) => updateItem(id, payload, config);
        if (changingUnitOrFamily && hasTransactionHistory) {
          await ownerVerification.run(
            "item_unit_change",
            id,
            `change '${form.name || "this item"}''s unit — it already has stock or transaction history`,
            performSave
          );
        } else {
          await performSave({});
        }
        showToast("Item updated.");
      } else {
        const created = await createItem(payload);
        showToast(`${created.name} was added.`);
      }
      await draft.discard();
      navigate("/inventory/items");
    } catch (err) {
      setFormError(getApiErrorMessage(err, "Couldn't save this item."));
      const apiFieldErrors = getApiFieldErrors(err);
      if (apiFieldErrors) {
        const flattened = {};
        Object.entries(apiFieldErrors).forEach(([field, messages]) => {
          flattened[field] = Array.isArray(messages) ? messages[0] : messages;
        });
        setFieldErrors((current) => ({ ...current, ...flattened }));
      }
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <div className="item-form-page">
      <InventoryTabs />

      <div className="item-form-page__header">
        <div>
          <h1 className="item-form-page__title">{isEditMode ? "Edit Item" : "Add Item"}</h1>
          {isEditMode && itemCode && <span className="item-form-page__code-badge">{itemCode}</span>}
        </div>
        <Link to="/inventory/items" className="btn btn--secondary">Cancel</Link>
      </div>

      <DraftsPanel
        module="inventory"
        formType={draftFormType}
        recordId={isEditMode ? id : ""}
        onContinue={handleContinueDraft}
      />

      {isLoading ? (
        <div className="item-form-page__loading">Loading...</div>
      ) : (
        <form className="item-form-page__card" onSubmit={handleSubmit} noValidate>
          {formError && <p className="item-form-page__form-error">{formError}</p>}

          <h2 className="item-form-page__section-title">Basics</h2>
          <div className="form-grid">
            <div className={`form-field form-field--span-2 ${fieldErrors.name ? "form-field--invalid" : ""}`}>
              <label className="form-field__label" htmlFor="name">Name *</label>
              <input
                id="name"
                className="form-input"
                value={form.name}
                onChange={(event) => updateField("name", event.target.value)}
                disabled={isSaving}
                autoFocus
              />
              {fieldErrors.name && <span className="form-field__error">{fieldErrors.name}</span>}
            </div>

            <div className="form-field form-field--span-2">
              <label className="form-field__label" htmlFor="description">Description</label>
              <textarea
                id="description"
                className="form-textarea"
                value={form.description}
                onChange={(event) => updateField("description", event.target.value)}
                disabled={isSaving}
              />
            </div>

            <div className="form-field">
              <label className="form-field__label" htmlFor="category">
                Category
                <button
                  type="button"
                  className="item-form-page__add-category-toggle"
                  onClick={() => {
                    setIsAddingCategory((current) => !current);
                    setCategoryError("");
                  }}
                  disabled={isSaving}
                >
                  {isAddingCategory ? "Cancel" : "+ Add new"}
                </button>
              </label>
              <select
                id="category"
                className="form-select"
                value={form.category}
                onChange={(event) => updateField("category", event.target.value)}
                disabled={isSaving}
              >
                <option value="">No category</option>
                {categories.map((option) => (
                  <option key={option.id} value={option.id}>{option.name}</option>
                ))}
              </select>
              {isAddingCategory && (
                <div className="item-form-page__add-category">
                  <input
                    className="form-input"
                    placeholder="Category name"
                    value={newCategoryName}
                    onChange={(event) => setNewCategoryName(event.target.value)}
                    disabled={isSavingCategory}
                  />
                  <input
                    className="form-input"
                    placeholder="Short code"
                    value={newCategoryCode}
                    onChange={(event) => setNewCategoryCode(event.target.value)}
                    disabled={isSavingCategory}
                  />
                  <button
                    type="button"
                    className="btn btn--sm"
                    onClick={handleCreateCategory}
                    disabled={isSavingCategory}
                  >
                    {isSavingCategory ? "Saving..." : "Save category"}
                  </button>
                  {categoryError && <span className="form-field__error">{categoryError}</span>}
                </div>
              )}
            </div>

            <div className="form-field">
              <label className="form-field__label" htmlFor="measurement_family">Measurement family</label>
              <select
                id="measurement_family"
                className="form-select"
                value={form.measurement_family}
                onChange={(event) => updateField("measurement_family", event.target.value)}
                disabled={isSaving}
              >
                {FAMILY_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                ))}
              </select>
              {/* Pre-handover fix — Unit-of-Measurement families. This
                  determines which units are selectable below — fixed
                  once transactions exist (module brief: "changing the
                  measurement family of an item that already has stock/
                  transactions could corrupt inventory"). */}
              {isEditMode && hasTransactionHistory && (
                <p className="form-field__hint">
                  This item already has stock or transaction history. Changing its measurement
                  family or unit will require Owner verification.
                </p>
              )}
            </div>

            <div className="form-field">
              <label className="form-field__label" htmlFor="unit">Unit of measurement</label>
              <select
                id="unit"
                className="form-select"
                value={form.unit}
                onChange={(event) => updateField("unit", event.target.value)}
                disabled={isSaving}
              >
                {(UNITS_BY_FAMILY[form.measurement_family] || []).map((opt) => (
                  <option key={opt.value} value={opt.value}>{opt.label}</option>
                ))}
              </select>
            </div>

            <div className="form-field">
              <label className="form-field__label" htmlFor="barcode">Barcode (optional)</label>
              <input
                id="barcode"
                className="form-input"
                value={form.barcode}
                onChange={(event) => updateField("barcode", event.target.value)}
                disabled={isSaving}
              />
            </div>

            <div className="form-field item-form-page__checkbox-field">
              <label className="form-field__label" htmlFor="is_active">
                <input
                  id="is_active"
                  type="checkbox"
                  checked={form.is_active}
                  onChange={(event) => updateField("is_active", event.target.checked)}
                  disabled={isSaving}
                />
                {" "}Active
              </label>
            </div>
          </div>

          <h2 className="item-form-page__section-title">Pricing</h2>
          <div className="form-grid">
            <div className={`form-field ${fieldErrors.purchase_price ? "form-field--invalid" : ""}`}>
              <label className="form-field__label" htmlFor="purchase_price">Purchase price</label>
              <input
                id="purchase_price"
                type="number" min="0" step="0.01"
                className="form-input"
                value={form.purchase_price}
                onChange={(event) => updateField("purchase_price", event.target.value)}
                disabled={isSaving}
              />
              {fieldErrors.purchase_price && <span className="form-field__error">{fieldErrors.purchase_price}</span>}
            </div>

            <div className={`form-field ${fieldErrors.selling_price ? "form-field--invalid" : ""}`}>
              <label className="form-field__label" htmlFor="selling_price">Selling price</label>
              <input
                id="selling_price"
                type="number" min="0" step="0.01"
                className="form-input"
                value={form.selling_price}
                onChange={(event) => updateField("selling_price", event.target.value)}
                disabled={isSaving}
              />
              {fieldErrors.selling_price && <span className="form-field__error">{fieldErrors.selling_price}</span>}
            </div>
          </div>

          <h2 className="item-form-page__section-title">Stock levels</h2>
          <p className="form-field__hint item-form-page__section-hint">
            These control the Low Stock / Out of Stock badges. Opening quantity is set afterward from the
            Stock page's Receive action, so it's recorded in movement history.
          </p>
          <div className="form-grid">
            <div className={`form-field ${fieldErrors.minimum_stock_level ? "form-field--invalid" : ""}`}>
              <label className="form-field__label" htmlFor="minimum_stock_level">Minimum stock level</label>
              <input
                id="minimum_stock_level"
                type="number" min="0" step="0.01"
                className="form-input"
                value={form.minimum_stock_level}
                onChange={(event) => updateField("minimum_stock_level", event.target.value)}
                disabled={isSaving}
              />
              {fieldErrors.minimum_stock_level && <span className="form-field__error">{fieldErrors.minimum_stock_level}</span>}
            </div>

            <div className={`form-field ${fieldErrors.reorder_level ? "form-field--invalid" : ""}`}>
              <label className="form-field__label" htmlFor="reorder_level">Reorder level</label>
              <input
                id="reorder_level"
                type="number" min="0" step="0.01"
                className="form-input"
                value={form.reorder_level}
                onChange={(event) => updateField("reorder_level", event.target.value)}
                disabled={isSaving}
              />
              {fieldErrors.reorder_level && <span className="form-field__error">{fieldErrors.reorder_level}</span>}
            </div>

            <div className={`form-field ${fieldErrors.maximum_stock_level ? "form-field--invalid" : ""}`}>
              <label className="form-field__label" htmlFor="maximum_stock_level">Maximum stock level (optional)</label>
              <input
                id="maximum_stock_level"
                type="number" min="0" step="0.01"
                className="form-input"
                value={form.maximum_stock_level}
                onChange={(event) => updateField("maximum_stock_level", event.target.value)}
                disabled={isSaving}
              />
              {fieldErrors.maximum_stock_level && <span className="form-field__error">{fieldErrors.maximum_stock_level}</span>}
            </div>
          </div>

          <div className="item-form-page__actions">
            <Link to="/inventory/items" className="btn btn--secondary">Cancel</Link>
            <button type="submit" className="btn btn--primary btn--form-submit" disabled={isSaving}>
              {isSaving ? "Saving..." : isEditMode ? "Save Changes" : "Add Item"}
            </button>
          </div>
        </form>
      )}

      {/* Pre-handover fix — Unit-of-Measurement families ("ITEM
          EDITING"). Same Owner-OTP dialog pattern used for Purchase/Sale
          edit locks elsewhere in the ERP. */}
      <OwnerVerificationDialog
        open={Boolean(ownerVerification.pending)}
        action={ownerVerification.pending?.action}
        targetId={ownerVerification.pending?.targetId}
        label={ownerVerification.pending?.label}
        onVerified={ownerVerification.handleVerified}
        onCancel={ownerVerification.cancel}
      />
    </div>
  );
}
