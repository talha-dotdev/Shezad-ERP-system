import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  createPurchase,
  getPurchase,
  updatePurchase,
} from "../../api/purchasesService.js";
import { createSupplier, listSuppliers, listMaterialCategories } from "../../api/suppliersService.js";
import { listWarehouses } from "../../api/coreService.js";
import { listItems } from "../../api/inventoryService.js";
import { formatCurrency, formatUnitPrice } from "../../utils/formatCurrency.js";
import { getApiErrorMessage, getApiFieldErrors } from "../../utils/apiError.js";
import { useToast } from "../../context/ToastContext.jsx";
import QuickAddItemModal from "./QuickAddItemModal.jsx";
import useDraftAutosave from "../../hooks/useDraftAutosave.js";
import DraftsPanel from "../../components/drafts/DraftsPanel.jsx";
import useOwnerVerifiedAction from "../../hooks/useOwnerVerifiedAction.js";
import OwnerVerificationDialog from "../../components/security/OwnerVerificationDialog.jsx";
import { unitOptionsForItem, convertToItemUnit, convertPriceToItemUnit } from "../../utils/unitFamilies.js";
import "./PurchaseFormPage.css";

const PAYMENT_METHODS = [
  { value: "", label: "Not set" },
  { value: "cash", label: "Cash" },
  { value: "bank_transfer", label: "Bank Transfer" },
  { value: "check", label: "Check" },
  { value: "online", label: "Online Payment" },
];


function emptyLine() {
  return {
    key: crypto.randomUUID(),
    item: "",
    quantity: "",
    unit: "pcs",
    rate: "",
    discount_amount: "0",
    tax_amount: "0",
    notes: "",
  };
}

const EMPTY_HEADER = {
  supplier: "",
  warehouse: "",
  order_date: new Date().toISOString().slice(0, 10),
  expected_delivery_date: "",
  payment_method: "",
  payment_terms_days: "",
  due_date: "",
  transport_charges: "0",
  other_charges: "0",
  notes: "",
  internal_remarks: "",
};

/** Client-side pre-check only — apps/purchases/serializers.py and
 * services.py remain the source of truth for every number here; this
 * just catches obvious mistakes before a round trip. */
function validate(header, lines, supplierMode, walkInSupplier) {
  const errors = {};
  if (supplierMode === "registered") {
    if (!header.supplier) errors.supplier = "Supplier is required.";
  } else {
    if (!walkInSupplier.company_name.trim()) errors["walk_in.company_name"] = "Name is required.";
    if (!walkInSupplier.mobile_primary.trim()) errors["walk_in.mobile_primary"] = "Phone number is required.";
  }
  if (!header.warehouse) errors.warehouse = "Warehouse is required.";
  if (lines.length === 0) errors.items = "At least one item is required.";
  lines.forEach((line, index) => {
    if (!line.item) errors[`items.${index}.item`] = "Select an item.";
    if (!line.quantity || Number(line.quantity) <= 0) errors[`items.${index}.quantity`] = "Must be greater than zero.";
    if (line.rate === "" || Number(line.rate) < 0) errors[`items.${index}.rate`] = "Cannot be negative.";
  });
  return errors;
}

function lineTotal(line) {
  const qty = Number(line.quantity) || 0;
  const rate = Number(line.rate) || 0;
  const discount = Number(line.discount_amount) || 0;
  const tax = Number(line.tax_amount) || 0;
  return qty * rate - discount + tax;
}

export default function PurchaseFormPage() {
  const { id } = useParams();
  const isEditMode = Boolean(id);
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [header, setHeader] = useState(EMPTY_HEADER);
  const [lines, setLines] = useState([emptyLine()]);
  const [purchaseNumber, setPurchaseNumber] = useState("");
  const [purchaseStatus, setPurchaseStatus] = useState("DRAFT");
  const [itemsLocked, setItemsLocked] = useState(false);

  const [suppliers, setSuppliers] = useState([]);
  const [supplierMode, setSupplierMode] = useState("registered"); // "registered" | "walk_in"
  const [walkInSupplier, setWalkInSupplier] = useState({ company_name: "", contact_person: "", mobile_primary: "", email: "" });
  const [warehouses, setWarehouses] = useState([]);
  const [items, setItems] = useState([]);
  const [categories, setCategories] = useState([]);
  // Pre-handover fix (Problem 2) — which line's item picker triggered
  // "+ Add New Item"; null means the modal is closed. Kept as a line
  // INDEX (not the line's own `key`) since that's what updateLine
  // already takes everywhere else in this file.
  const [quickAddLineIndex, setQuickAddLineIndex] = useState(null);

  const [fieldErrors, setFieldErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [isLoading, setIsLoading] = useState(isEditMode);
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    listSuppliers({ page_size: 200, status: "active" })
      .then((result) => setSuppliers(result.results || []))
      .catch(() => setSuppliers([]));
    listWarehouses({ page_size: 200, is_active: true })
      .then((result) => setWarehouses(result.results || []))
      .catch(() => setWarehouses([]));
    listItems({ page_size: 500, is_active: true })
      .then((result) => setItems(result.results || []))
      .catch(() => setItems([]));
    listMaterialCategories({ page_size: 100, is_active: true })
      .then((result) => setCategories(result.results || []))
      .catch(() => setCategories([]));
  }, []);

  const loadPurchase = useCallback(async () => {
    setIsLoading(true);
    setFormError("");
    try {
      const purchase = await getPurchase(id);
      setPurchaseNumber(purchase.purchase_number);
      setPurchaseStatus(purchase.status);
      // Per user request — items (and the header) are no longer fully
      // locked once a purchase leaves Draft; editing them now requires
      // Owner verification instead (see handleSubmit) rather than being
      // blocked outright. Only a Cancelled purchase is still fully
      // locked — the backend itself rejects any edit to one outright.
      setItemsLocked(purchase.status === "CANCELLED");
      setHeader({
        supplier: purchase.supplier,
        warehouse: purchase.warehouse,
        order_date: purchase.order_date,
        expected_delivery_date: purchase.expected_delivery_date || "",
        payment_method: purchase.payment_method || "",
        payment_terms_days: String(purchase.payment_terms_days ?? ""),
        due_date: purchase.due_date || "",
        transport_charges: String(purchase.transport_charges ?? "0"),
        other_charges: String(purchase.other_charges ?? "0"),
        notes: purchase.notes || "",
        internal_remarks: purchase.internal_remarks || "",
      });
      setLines(
        (purchase.items || []).map((item) => ({
          key: item.id,
          item: item.item,
          quantity: String(item.quantity),
          unit: item.unit,
          rate: String(item.rate),
          discount_amount: String(item.discount_amount ?? "0"),
          tax_amount: String(item.tax_amount ?? "0"),
          notes: item.notes || "",
        }))
      );
    } catch (err) {
      setFormError(getApiErrorMessage(err, "Couldn't load this purchase."));
    } finally {
      setIsLoading(false);
    }
  }, [id]);

  useEffect(() => {
    if (isEditMode) loadPurchase();
  }, [isEditMode, loadPurchase]);

  // Pre-handover fix (Problem 4) — draft autosave, "New Purchase" only
  // (same reasoning as SalesOrderFormPage.jsx: editing an already-
  // created purchase is untouched, `enabled: !isEditMode`).
  const draftTitle =
    supplierMode === "registered"
      ? suppliers.find((s) => s.id === header.supplier)?.company_name || "New purchase"
      : walkInSupplier.company_name || "New purchase";
  const isDraftDirty = useMemo(() => {
    const { order_date: _emptyDate, ...emptyRest } = EMPTY_HEADER;
    const { order_date: _headerDate, ...headerRest } = header;
    const headerChanged = JSON.stringify(headerRest) !== JSON.stringify(emptyRest);
    const linesChanged = lines.some((l) => l.item || l.quantity || l.rate);
    const supplierChanged =
      supplierMode !== "registered" &&
      (walkInSupplier.company_name || walkInSupplier.mobile_primary);
    return headerChanged || linesChanged || Boolean(header.supplier) || Boolean(supplierChanged);
  }, [header, lines, supplierMode, walkInSupplier]);
  const draft = useDraftAutosave({
    module: "purchases",
    formType: "new_purchase",
    title: draftTitle,
    data: { header, lines, supplierMode, walkInSupplier },
    isDirty: isDraftDirty,
    enabled: !isEditMode,
  });

  function handleContinueDraft(pickedDraft) {
    const saved = pickedDraft.data || {};
    if (saved.header) setHeader(saved.header);
    if (saved.lines) setLines(saved.lines);
    if (saved.supplierMode) setSupplierMode(saved.supplierMode);
    if (saved.walkInSupplier) setWalkInSupplier(saved.walkInSupplier);
    draft.resumeFrom(pickedDraft);
  }

  // Per user request — editing a purchase that's no longer a Draft is
  // now an Owner-Verified Sensitive Action rather than blocked outright
  // (see handleSubmit). Reuses the same
  // useOwnerVerifiedAction/OwnerVerificationDialog pair used elsewhere.
  const ownerVerification = useOwnerVerifiedAction();
  const needsOwnerApproval = isEditMode && purchaseStatus !== "DRAFT" && purchaseStatus !== "CANCELLED";

  function updateWalkInField(field, value) {
    setWalkInSupplier((current) => ({ ...current, [field]: value }));
    setFieldErrors((current) => ({ ...current, [`walk_in.${field}`]: undefined }));
  }

  function updateHeaderField(field, value) {
    setHeader((current) => ({ ...current, [field]: value }));
    setFieldErrors((current) => ({ ...current, [field]: undefined }));
  }

  function updateLine(index, field, value) {
    setLines((current) =>
      current.map((line, lineIndex) => {
        if (lineIndex !== index) return line;
        const updated = { ...line, [field]: value };
        if (field === "item") {
          const selectedItem = items.find((candidate) => candidate.id === value);
          if (selectedItem) updated.unit = selectedItem.unit;
        }
        return updated;
      })
    );
    setFieldErrors((current) => ({ ...current, [`items.${index}.${field}`]: undefined }));
  }

  function addLine() {
    setLines((current) => [...current, emptyLine()]);
  }

  function removeLine(index) {
    setLines((current) => current.filter((_, lineIndex) => lineIndex !== index));
  }

  /** Pre-handover fix (Problem 2) — the new item becomes selectable in
   * the dropdown immediately (no re-fetch needed) AND is auto-selected
   * into the exact row whose "+ Add New Item" was clicked, preserving
   * everything else already entered in that row (quantity/rate/etc.) —
   * "the user should not have to navigate away" and shouldn't lose any
   * data already typed either.
   *
   * Deliberately does NOT call the generic updateLine() helper here:
   * updateLine's own "auto-sync unit from the selected item" logic
   * looks the item up in the `items` state array, but setItems() above
   * hasn't re-rendered yet by the time this runs (same-tick state
   * update), so that lookup would still miss the item we just created
   * and leave `unit` unset. Setting `item`/`unit` directly from the
   * `created` object we already have in hand sidesteps that stale-
   * closure problem entirely. */
  function handleItemCreated(created) {
    setItems((current) => [...current, created]);
    if (quickAddLineIndex !== null) {
      const index = quickAddLineIndex;
      setLines((current) =>
        current.map((line, lineIndex) =>
          lineIndex === index ? { ...line, item: created.id, unit: created.unit } : line
        )
      );
      setFieldErrors((current) => ({ ...current, [`items.${index}.item`]: undefined }));
    }
    setQuickAddLineIndex(null);
    showToast(`${created.name} added to inventory.`);
  }

  const totals = useMemo(() => {
    const subtotal = lines.reduce((sum, line) => sum + (Number(line.quantity) || 0) * (Number(line.rate) || 0), 0);
    const discount = lines.reduce((sum, line) => sum + (Number(line.discount_amount) || 0), 0);
    const tax = lines.reduce((sum, line) => sum + (Number(line.tax_amount) || 0), 0);
    const transport = Number(header.transport_charges) || 0;
    const other = Number(header.other_charges) || 0;
    const grandTotal = subtotal - discount + tax + transport + other;
    return { subtotal, discount, tax, transport, other, grandTotal };
  }, [lines, header.transport_charges, header.other_charges]);

  /* Pre-handover fix — landed cost precision / unit-aware pricing. Live,
   * display-only preview of each line's landed unit cost while typing —
   * mirrors apps.purchases.services.recalculate_purchase_totals'
   * proportional-by-value allocation exactly (same formula, JS instead
   * of Decimal), so the number shown here matches what the backend will
   * actually save once submitted. Converted into the ITEM's own base
   * unit (not the purchase line's own unit) via convertPriceToItemUnit,
   * since that's the actual cost basis that ends up in
   * Stock.average_cost — e.g. a line entered in TON against a
   * KG-stocked item previews its landed cost as Rs/kg, matching what
   * inventory will actually record.
   *
   * A client-side JS float division here is fine for a live preview
   * (never saved, never authoritative) — the real calculation, the one
   * that matters, is always redone server-side in exact Decimal
   * arithmetic on submit (apps.purchases.services.
   * recalculate_purchase_totals), which is what actually gets stored. */
  const landedCostPreviews = useMemo(() => {
    const baseValues = lines.map((line) => {
      const qty = Number(line.quantity) || 0;
      const rate = Number(line.rate) || 0;
      const discount = Number(line.discount_amount) || 0;
      const tax = Number(line.tax_amount) || 0;
      return Math.max(qty * rate - discount + tax, 0);
    });
    const totalBaseValue = baseValues.reduce((sum, v) => sum + v, 0);
    const extraCharges = totals.transport + totals.other;

    return lines.map((line, index) => {
      const qty = Number(line.quantity) || 0;
      if (!qty || !line.item) return null;
      const selectedItem = items.find((candidate) => candidate.id === line.item);
      if (!selectedItem) return null;

      const share = totalBaseValue > 0 ? baseValues[index] / totalBaseValue : 0;
      const allocated = extraCharges * share;
      const landedTotal = baseValues[index] + allocated;
      const landedPerLineUnit = landedTotal / qty;
      const landedPerItemUnit = convertPriceToItemUnit(selectedItem.unit, landedPerLineUnit, line.unit || selectedItem.unit);
      if (landedPerItemUnit === null) return null;
      return { costPerItemUnit: landedPerItemUnit, itemUnit: selectedItem.unit };
    });
  }, [lines, items, totals.transport, totals.other]);

  async function handleSubmit(event) {
    event.preventDefault();
    setFormError("");

    const clientErrors = validate(header, lines, supplierMode, walkInSupplier);
    if (Object.keys(clientErrors).length > 0) {
      setFieldErrors(clientErrors);
      setFormError("Please fix the highlighted fields.");
      return;
    }

    setIsSaving(true);

    let supplierId = header.supplier;
    if (supplierMode === "walk_in") {
      try {
        const created = await createSupplier({
          company_name: walkInSupplier.company_name.trim(),
          contact_person: walkInSupplier.contact_person.trim(),
          mobile_primary: walkInSupplier.mobile_primary.trim(),
          email: walkInSupplier.email.trim(),
          is_walk_in: true,
        });
        supplierId = created.id;
        showToast(`${created.company_name} added as a supplier.`);
      } catch (err) {
        const message = getApiErrorMessage(err, "Couldn't add this walk-in supplier.");
        setFormError(message);
        showToast(message, { variant: "error" });
        setIsSaving(false);
        return;
      }
    }

    const payload = {
      supplier: supplierId,
      warehouse: header.warehouse,
      order_date: header.order_date,
      expected_delivery_date: header.expected_delivery_date || null,
      payment_method: header.payment_method || "",
      payment_terms_days: header.payment_terms_days || 0,
      due_date: header.due_date || null,
      transport_charges: header.transport_charges || "0",
      other_charges: header.other_charges || "0",
      notes: header.notes,
      internal_remarks: header.internal_remarks,
    };

    // Per user request — items are no longer restricted to Draft-only
    // editing; they're now always sent, but editing them (along with
    // the header) on a non-Draft purchase requires Owner verification
    // (see below) instead of being silently rejected. Only truly
    // locked (Cancelled) purchases skip sending items at all.
    if (!itemsLocked) {
      payload.items = lines.map((line) => ({
        item: line.item,
        quantity: line.quantity,
        unit: line.unit,
        rate: line.rate,
        discount_amount: line.discount_amount || "0",
        tax_amount: line.tax_amount || "0",
        notes: line.notes,
      }));
    }

    try {
      const performSave = (config) =>
        isEditMode ? updatePurchase(id, payload, config) : createPurchase(payload, config);

      let saved;
      if (needsOwnerApproval) {
        // Per user request — this purchase has already been Ordered/
        // Received/etc., so correcting a mistake in it now requires
        // Owner sign-off. `targetId` is left null on purpose — see the
        // identical reasoning in SalesOrderFormPage.jsx's handleSubmit;
        // useOwnerVerifiedAction reads it from the backend's 403
        // response instead of the frontend trying to reproduce it.
        saved = await ownerVerification.run(
          "purchase.edit_locked",
          null,
          "edit this purchase, which is no longer a draft",
          performSave
        );
      } else {
        saved = await performSave({});
      }

      showToast(isEditMode ? "Purchase updated." : "Purchase created.");
      // Pre-handover fix (Problem 4) — only reached after the create/
      // update above succeeds; a failed submission never discards the
      // draft (doc: "If submission fails: KEEP THE DRAFT").
      if (!isEditMode) await draft.discard();
      navigate(`/purchases/${saved.id}`);
    } catch (err) {
      const message = getApiErrorMessage(err, "Couldn't save this purchase.");
      setFormError(message);
      showToast(message, { variant: "error" });
      const apiFieldErrors = getApiFieldErrors(err);
      if (apiFieldErrors) {
        const flattened = {};
        Object.entries(apiFieldErrors).forEach(([key, messages]) => {
          flattened[key] = Array.isArray(messages) ? messages[0] : String(messages);
        });
        setFieldErrors(flattened);
      }
    } finally {
      setIsSaving(false);
    }
  }

  if (isLoading) {
    return (
      <div className="purchase-form-page">
        <p className="purchase-form-page__loading">Loading purchase...</p>
      </div>
    );
  }

  return (
    <div className="purchase-form-page">
      <div className="purchase-form-page__header">
        <div>
          <p className="purchase-form-page__breadcrumb">
            <Link to="/purchases">Purchases</Link> / {isEditMode ? "Edit" : "New"}
          </p>
          <h1 className="purchase-form-page__title">{isEditMode ? "Edit Purchase" : "New Purchase"}</h1>
        </div>
        {isEditMode && purchaseNumber && (
          <span className="purchase-form-page__code-badge">{purchaseNumber}</span>
        )}
      </div>

      {!isEditMode && (
        <DraftsPanel module="purchases" formType="new_purchase" onContinue={handleContinueDraft} />
      )}

      <form className="purchase-form-page__card" onSubmit={handleSubmit} noValidate>
        {formError && <p className="purchase-form-page__form-error">{formError}</p>}

        {itemsLocked && (
          <p className="purchase-form-page__notice">
            This purchase order is cancelled — it can no longer be edited.
          </p>
        )}
        {needsOwnerApproval && (
          <p className="purchase-form-page__notice">
            This purchase is {purchaseStatus.toLowerCase().replace("_", " ")} — saving changes
            will require a verification code sent to the account Owner.
          </p>
        )}

        <h2 className="purchase-form-page__section-title">Supplier</h2>
        {!isEditMode && (
          <div className="purchase-form-page__supplier-toggle" role="tablist" aria-label="Supplier type">
            <button
              type="button"
              role="tab"
              aria-selected={supplierMode === "registered"}
              className={`purchase-form-page__toggle-btn${supplierMode === "registered" ? " purchase-form-page__toggle-btn--active" : ""}`}
              onClick={() => setSupplierMode("registered")}
              disabled={isSaving}
            >
              Registered Supplier
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={supplierMode === "walk_in"}
              className={`purchase-form-page__toggle-btn${supplierMode === "walk_in" ? " purchase-form-page__toggle-btn--active" : ""}`}
              onClick={() => setSupplierMode("walk_in")}
              disabled={isSaving}
            >
              Walk-in Supplier
            </button>
          </div>
        )}

        {supplierMode === "registered" || isEditMode ? (
          <div className="form-grid">
            <div className={`form-field form-field--span-2 ${fieldErrors.supplier ? "form-field--invalid" : ""}`}>
              <label className="form-field__label" htmlFor="supplier">
                Supplier *
              </label>
              <select
                id="supplier"
                className="form-select"
                value={header.supplier}
                onChange={(event) => updateHeaderField("supplier", event.target.value)}
                disabled={isSaving}
              >
                <option value="">Select a supplier</option>
                {suppliers.map((supplier) => (
                  <option key={supplier.id} value={supplier.id}>
                    {supplier.company_name}
                  </option>
                ))}
              </select>
              {fieldErrors.supplier && <span className="form-field__error">{fieldErrors.supplier}</span>}
            </div>
          </div>
        ) : (
          <div className="form-grid">
            <p className="purchase-form-page__walk-in-hint form-field--span-2">
              For a new party who's come to sell to you right now — a person or a company — and isn't in your
              Suppliers list yet. This creates a real supplier record you can complete later from the Suppliers section.
            </p>
            <div className={`form-field ${fieldErrors["walk_in.company_name"] ? "form-field--invalid" : ""}`}>
              <label className="form-field__label" htmlFor="walk-in-name">
                Name / Company Name *
              </label>
              <input
                id="walk-in-name"
                className="form-input"
                value={walkInSupplier.company_name}
                onChange={(event) => updateWalkInField("company_name", event.target.value)}
                disabled={isSaving}
              />
              {fieldErrors["walk_in.company_name"] && (
                <span className="form-field__error">{fieldErrors["walk_in.company_name"]}</span>
              )}
            </div>
            <div className={`form-field ${fieldErrors["walk_in.mobile_primary"] ? "form-field--invalid" : ""}`}>
              <label className="form-field__label" htmlFor="walk-in-phone">
                Phone Number *
              </label>
              <input
                id="walk-in-phone"
                className="form-input"
                value={walkInSupplier.mobile_primary}
                onChange={(event) => updateWalkInField("mobile_primary", event.target.value)}
                disabled={isSaving}
              />
              {fieldErrors["walk_in.mobile_primary"] && (
                <span className="form-field__error">{fieldErrors["walk_in.mobile_primary"]}</span>
              )}
            </div>
            <div className="form-field">
              <label className="form-field__label" htmlFor="walk-in-contact">
                Contact Person
              </label>
              <input
                id="walk-in-contact"
                className="form-input"
                value={walkInSupplier.contact_person}
                onChange={(event) => updateWalkInField("contact_person", event.target.value)}
                disabled={isSaving}
              />
            </div>
            <div className="form-field">
              <label className="form-field__label" htmlFor="walk-in-email">
                Email
              </label>
              <input
                id="walk-in-email"
                type="email"
                className="form-input"
                value={walkInSupplier.email}
                onChange={(event) => updateWalkInField("email", event.target.value)}
                disabled={isSaving}
              />
            </div>
          </div>
        )}

        <h2 className="purchase-form-page__section-title">Purchase Details</h2>
        <div className="form-grid">
          <div className={`form-field ${fieldErrors.warehouse ? "form-field--invalid" : ""}`}>
            <label className="form-field__label" htmlFor="warehouse">
              Warehouse *
            </label>
            <select
              id="warehouse"
              className="form-select"
              value={header.warehouse}
              onChange={(event) => updateHeaderField("warehouse", event.target.value)}
              disabled={isSaving}
            >
              <option value="">Select a warehouse</option>
              {warehouses.map((warehouse) => (
                <option key={warehouse.id} value={warehouse.id}>
                  {warehouse.name}
                </option>
              ))}
            </select>
            {fieldErrors.warehouse && <span className="form-field__error">{fieldErrors.warehouse}</span>}
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="order_date">
              Order Date
            </label>
            <input
              id="order_date"
              type="date"
              className="form-input"
              value={header.order_date}
              onChange={(event) => updateHeaderField("order_date", event.target.value)}
              disabled={isSaving}
            />
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="expected_delivery_date">
              Expected Delivery Date
            </label>
            <input
              id="expected_delivery_date"
              type="date"
              className="form-input"
              value={header.expected_delivery_date}
              onChange={(event) => updateHeaderField("expected_delivery_date", event.target.value)}
              disabled={isSaving}
            />
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="payment_method">
              Payment Method
            </label>
            <select
              id="payment_method"
              className="form-select"
              value={header.payment_method}
              onChange={(event) => updateHeaderField("payment_method", event.target.value)}
              disabled={isSaving}
            >
              {PAYMENT_METHODS.map((option) => (
                <option key={option.value || "none"} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="payment_terms_days">
              Payment Terms (days)
            </label>
            <input
              id="payment_terms_days"
              type="number"
              min="0"
              className="form-input"
              placeholder="Defaults to supplier's terms"
              value={header.payment_terms_days}
              onChange={(event) => updateHeaderField("payment_terms_days", event.target.value)}
              disabled={isSaving}
            />
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="due_date">
              Due Date
            </label>
            <input
              id="due_date"
              type="date"
              className="form-input"
              value={header.due_date}
              onChange={(event) => updateHeaderField("due_date", event.target.value)}
              disabled={isSaving}
            />
          </div>
        </div>

        <h2 className="purchase-form-page__section-title">Items</h2>
        {fieldErrors.items && <p className="form-field__error">{fieldErrors.items}</p>}
        <div className="purchase-form-page__items-wrap">
          <table className="purchase-form-page__items-table">
            <thead>
              <tr>
                <th>Item</th>
                <th>Qty</th>
                <th>Unit</th>
                <th>Rate</th>
                <th>Discount</th>
                <th>Tax</th>
                <th>Line Total</th>
                {!itemsLocked && <th></th>}
              </tr>
            </thead>
            <tbody>
              {lines.map((line, index) => (
                <tr key={line.key}>
                  <td>
                    <select
                      className="form-select"
                      value={line.item}
                      onChange={(event) => updateLine(index, "item", event.target.value)}
                      disabled={isSaving || itemsLocked}
                    >
                      <option value="">Select item</option>
                      {items.map((invItem) => (
                        <option key={invItem.id} value={invItem.id}>
                          {invItem.name} {invItem.item_code ? `(${invItem.item_code})` : ""}
                        </option>
                      ))}
                    </select>
                    {!itemsLocked && (
                      <button
                        type="button"
                        className="purchase-form-page__quick-add-item"
                        onClick={() => setQuickAddLineIndex(index)}
                        disabled={isSaving}
                      >
                        + Add New Item
                      </button>
                    )}
                    {fieldErrors[`items.${index}.item`] && (
                      <span className="form-field__error">{fieldErrors[`items.${index}.item`]}</span>
                    )}
                  </td>
                  <td>
                    <input
                      type="number"
                      min="0.01"
                      step="0.01"
                      className="form-input purchase-form-page__num-input"
                      value={line.quantity}
                      onChange={(event) => updateLine(index, "quantity", event.target.value)}
                      disabled={isSaving || itemsLocked}
                    />
                    {fieldErrors[`items.${index}.quantity`] && (
                      <span className="form-field__error">{fieldErrors[`items.${index}.quantity`]}</span>
                    )}
                  </td>
                  <td>
                    <select
                      className="form-select purchase-form-page__unit-select"
                      value={line.unit}
                      onChange={(event) => updateLine(index, "unit", event.target.value)}
                      disabled={isSaving || itemsLocked}
                    >
                      {/* Pre-handover fix — Unit-of-Measurement families.
                          Filtered to units compatible with this line's
                          selected item (same measurement family) —
                          e.g. Oil never shows KG. Falls back to every
                          unit only while no item is selected yet. */}
                      {unitOptionsForItem(items.find((candidate) => candidate.id === line.item)).map(
                        ({ value, label }) => (
                          <option key={value} value={value}>
                            {label}
                          </option>
                        )
                      )}
                    </select>
                  </td>
                  <td>
                    <input
                      type="number"
                      min="0"
                      step="0.01"
                      className="form-input purchase-form-page__num-input"
                      value={line.rate}
                      onChange={(event) => updateLine(index, "rate", event.target.value)}
                      disabled={isSaving || itemsLocked}
                    />
                    {fieldErrors[`items.${index}.rate`] && (
                      <span className="form-field__error">{fieldErrors[`items.${index}.rate`]}</span>
                    )}
                  </td>
                  <td>
                    <input
                      type="number"
                      min="0"
                      step="0.01"
                      className="form-input purchase-form-page__num-input"
                      value={line.discount_amount}
                      onChange={(event) => updateLine(index, "discount_amount", event.target.value)}
                      disabled={isSaving || itemsLocked}
                    />
                  </td>
                  <td>
                    <input
                      type="number"
                      min="0"
                      step="0.01"
                      className="form-input purchase-form-page__num-input"
                      value={line.tax_amount}
                      onChange={(event) => updateLine(index, "tax_amount", event.target.value)}
                      disabled={isSaving || itemsLocked}
                    />
                  </td>
                  <td className="purchase-form-page__line-total">
                    {formatCurrency(lineTotal(line))}
                    {/* Pre-handover fix — landed cost precision (Problem 1).
                        Live preview only; the authoritative figure is
                        always recalculated server-side on save via
                        apps.purchases.services.recalculate_purchase_totals. */}
                    {landedCostPreviews[index] && (
                      <div className="purchase-form-page__landed-cost-preview">
                        ≈ {formatUnitPrice(landedCostPreviews[index].costPerItemUnit, landedCostPreviews[index].itemUnit)} landed
                      </div>
                    )}
                  </td>
                  {!itemsLocked && (
                    <td>
                      <button
                        type="button"
                        className="btn btn--secondary btn--sm"
                        onClick={() => removeLine(index)}
                        disabled={isSaving || lines.length === 1}
                      >
                        Remove
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!itemsLocked && (
          <button type="button" className="btn btn--secondary btn--sm purchase-form-page__add-line" onClick={addLine} disabled={isSaving}>
            + Add Item
          </button>
        )}

        <h2 className="purchase-form-page__section-title">Charges</h2>
        <div className="form-grid">
          <div className="form-field">
            <label className="form-field__label" htmlFor="transport_charges">
              Transport Charges
            </label>
            <input
              id="transport_charges"
              type="number"
              min="0"
              step="0.01"
              className="form-input"
              value={header.transport_charges}
              onChange={(event) => updateHeaderField("transport_charges", event.target.value)}
              disabled={isSaving}
            />
          </div>
          <div className="form-field">
            <label className="form-field__label" htmlFor="other_charges">
              Other Charges
            </label>
            <input
              id="other_charges"
              type="number"
              min="0"
              step="0.01"
              className="form-input"
              value={header.other_charges}
              onChange={(event) => updateHeaderField("other_charges", event.target.value)}
              disabled={isSaving}
            />
          </div>
        </div>

        <div className="purchase-form-page__totals">
          <div>
            <span>Subtotal</span>
            <span>{formatCurrency(totals.subtotal)}</span>
          </div>
          <div>
            <span>Discount</span>
            <span>- {formatCurrency(totals.discount)}</span>
          </div>
          <div>
            <span>Tax</span>
            <span>+ {formatCurrency(totals.tax)}</span>
          </div>
          <div>
            <span>Transport</span>
            <span>+ {formatCurrency(totals.transport)}</span>
          </div>
          <div>
            <span>Other Charges</span>
            <span>+ {formatCurrency(totals.other)}</span>
          </div>
          <div className="purchase-form-page__totals-grand">
            <span>Grand Total (estimated)</span>
            <span>{formatCurrency(totals.grandTotal)}</span>
          </div>
          <p className="purchase-form-page__totals-note">
            Final totals are calculated and saved by the server — this is a preview only.
            {(Number(totals.transport) > 0 || Number(totals.other) > 0) && (
              <> Transport/other charges will be allocated across each item's landed unit
              cost (proportional to its share of the purchase value) once saved — see the
              purchase's detail page for the per-item breakdown.</>
            )}
          </p>
        </div>

        <h2 className="purchase-form-page__section-title">Notes</h2>
        <div className="form-grid">
          <div className="form-field form-field--span-2">
            <label className="form-field__label" htmlFor="notes">
              Notes
            </label>
            <textarea
              id="notes"
              className="form-textarea"
              rows={3}
              value={header.notes}
              onChange={(event) => updateHeaderField("notes", event.target.value)}
              disabled={isSaving}
            />
          </div>
          <div className="form-field form-field--span-2">
            <label className="form-field__label" htmlFor="internal_remarks">
              Internal Remarks (not shown on printed invoice)
            </label>
            <textarea
              id="internal_remarks"
              className="form-textarea"
              rows={3}
              value={header.internal_remarks}
              onChange={(event) => updateHeaderField("internal_remarks", event.target.value)}
              disabled={isSaving}
            />
          </div>
        </div>

        <div className="purchase-form-page__actions">
          <Link to={isEditMode ? `/purchases/${id}` : "/purchases"} className="btn btn--secondary">
            Cancel
          </Link>
          <button type="submit" className="btn btn--primary btn--form-submit" disabled={isSaving}>
            {isSaving ? "Saving..." : isEditMode ? "Save Changes" : "Create Purchase"}
          </button>
        </div>
      </form>

      <QuickAddItemModal
        open={quickAddLineIndex !== null}
        categories={categories}
        onClose={() => setQuickAddLineIndex(null)}
        onCreated={handleItemCreated}
      />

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
