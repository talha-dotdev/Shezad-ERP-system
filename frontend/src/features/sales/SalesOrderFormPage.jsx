import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { createSalesOrder, getSalesOrder, updateSalesOrder } from "../../api/salesService.js";
import { listCustomers } from "../../api/customersService.js";
import { listItems, getItem } from "../../api/inventoryService.js";
import { unitOptionsForItem, convertToItemUnit, convertPriceFromItemUnit, convertPriceBetweenUnits } from "../../utils/unitFamilies.js";
import { listWarehouses } from "../../api/coreService.js";
import { formatCurrency, formatUnitPrice } from "../../utils/formatCurrency.js";
import { getApiErrorMessage, getApiFieldErrors } from "../../utils/apiError.js";
import useDraftAutosave from "../../hooks/useDraftAutosave.js";
import DraftsPanel from "../../components/drafts/DraftsPanel.jsx";
import useOwnerVerifiedAction from "../../hooks/useOwnerVerifiedAction.js";
import OwnerVerificationDialog from "../../components/security/OwnerVerificationDialog.jsx";
import { useToast } from "../../context/ToastContext.jsx";
import "./SalesOrderFormPage.css";

const EMPTY_LINE = { item: "", unit: "", quantity_ordered: "", rate: "", discount: "0", tax: "0" };

const EMPTY_FORM = {
  customerType: "registered", // "registered" | "walk_in"
  customer: "",
  walk_in_customer_name: "",
  walk_in_customer_phone: "",
  warehouse: "",
  sale_date: new Date().toISOString().slice(0, 10),
  payment_terms: "cash",
  due_date: "",
  discount: "0",
  tax: "0",
  transport_charges: "0",
  other_charges: "0",
  notes: "",
  internal_remarks: "",
};

// Pre-handover fix — Unit-of-Measurement families. Unit dropdown
// options are sourced per-line from unitOptionsForItem (see
// frontend/src/utils/unitFamilies.js), filtered to the selected item's
// compatible units — no static list needed here anymore.

const PAYMENT_TERMS_OPTIONS = [
  { value: "cash", label: "Cash" },
  { value: "due_on_receipt", label: "Due on Receipt" },
  { value: "net_7", label: "7 Days" },
  { value: "net_15", label: "15 Days" },
  { value: "net_30", label: "30 Days" },
  { value: "net_60", label: "60 Days" },
];

function lineTotal(line) {
  const qty = Number(line.quantity_ordered) || 0;
  const rate = Number(line.rate) || 0;
  const discount = Number(line.discount) || 0;
  const tax = Number(line.tax) || 0;
  return qty * rate - discount + tax;
}

// Pre-handover fix — Unit-of-Measurement families. Live stock preview
// now uses the shared convertToItemUnit (frontend/src/utils/
// unitFamilies.js), generalized to WEIGHT/VOLUME/LENGTH/COUNT — not
// just kg<->ton — so e.g. a Cable sold in CM against a METER-stocked
// item also gets a correct live preview, not just weight items.


/** Live, client-side preview of stock availability for one line — the
 * real, race-safe enforcement is still apps.sales.services.confirm_sale
 * (server-side, row-locked) on submit; this is purely so the person
 * finds out about a shortage while typing instead of after confirming. */
function stockAvailabilityFor(line, warehouseId, itemDetailsById) {
  if (!line.item || !warehouseId) return null;
  const detail = itemDetailsById[line.item];
  if (!detail) return { loading: true };

  const itemUnit = detail.unit;
  const saleUnit = line.unit || itemUnit;
  const requested = Number(line.quantity_ordered);
  if (!requested || requested <= 0) return null;

  const requiredInItemUnit = convertToItemUnit(itemUnit, requested, saleUnit);
  if (requiredInItemUnit === null) {
    return { unresolvedUnit: true };
  }

  const stockRow = (detail.stock_by_warehouse || []).find((row) => row.warehouse === warehouseId);
  const available = stockRow ? Number(stockRow.available_quantity) : 0;

  if (available <= 0) {
    return { status: "out_of_stock", available: 0, requested: requiredInItemUnit, unit: itemUnit };
  }
  if (requiredInItemUnit > available) {
    return {
      status: "insufficient",
      available,
      requested: requiredInItemUnit,
      shortage: requiredInItemUnit - available,
      unit: itemUnit,
    };
  }
  return { status: "ok", available, requested: requiredInItemUnit, unit: itemUnit };
}

/** Pre-handover fix — unit-aware pricing (Problem 2). Live, display-
 * only preview of this line's INVENTORY COST BASIS in whatever unit was
 * selected — deliberately separate from and never mixed with the
 * selling price the person is typing into `rate` (module brief: "Do
 * NOT confuse [inventory cost] with selling price... the inventory
 * cost is the cost basis, the selling price is what the user charges
 * the customer"). Always recomputed fresh from the item's current
 * average_cost (the canonical, full-precision cost basis returned by
 * ItemDetailSerializer.get_average_cost) — never a rounded value
 * stored anywhere. Purely informational for the person creating the
 * sale; has no effect on what gets saved (COGS/profit calculation is
 * Profit & Loss, explicitly out of scope here). */
function costBasisFor(line, itemDetailsById) {
  if (!line.item) return null;
  const detail = itemDetailsById[line.item];
  if (!detail || detail.average_cost === undefined) return null;

  const itemUnit = detail.unit;
  const saleUnit = line.unit || itemUnit;
  const quantity = Number(line.quantity_ordered);
  if (!quantity || quantity <= 0) return null;

  const costPerSaleUnit = convertPriceFromItemUnit(itemUnit, Number(detail.average_cost), saleUnit);
  if (costPerSaleUnit === null) return null;

  return { costPerUnit: costPerSaleUnit, unit: saleUnit, total: costPerSaleUnit * quantity };
}

/** Client-side checks catch obvious mistakes before a round trip; the
 * server-side validation in apps/sales/serializers.py + services.py
 * remains the source of truth (customer org match, credit limit at
 * confirm-time, etc). */
function validate(form, lines) {
  const errors = {};
  if (form.customerType === "registered" && !form.customer) {
    errors.customer = "Select a customer.";
  }
  if (form.customerType === "walk_in" && !form.walk_in_customer_name.trim()) {
    errors.walk_in_customer_name = "Enter the walk-in customer's name.";
  }
  if (!form.warehouse) errors.warehouse = "Select a warehouse.";
  if (!form.sale_date) errors.sale_date = "Sale date is required.";
  if (lines.length === 0 || lines.every((l) => !l.item)) {
    errors.items = "Add at least one item.";
  }
  return errors;
}

export default function SalesOrderFormPage() {
  const { id } = useParams();
  const isEditMode = Boolean(id);
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [form, setForm] = useState(EMPTY_FORM);
  const [lines, setLines] = useState([{ ...EMPTY_LINE }]);
  const [saleNumber, setSaleNumber] = useState("");
  const [status, setStatus] = useState("draft");

  const [customers, setCustomers] = useState([]);
  const [items, setItems] = useState([]);
  const [warehouses, setWarehouses] = useState([]);

  const [fieldErrors, setFieldErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [isLoading, setIsLoading] = useState(isEditMode);
  const [isSaving, setIsSaving] = useState(false);

  // Pre-handover fix (Problem 1/2 — stock validation while entering a
  // sale). Cache of full Item detail (including stock_by_warehouse) per
  // item id, fetched lazily the first time a line picks that item —
  // reused across every line and re-used if the same item is picked
  // again, rather than re-fetching per line/per keystroke.
  const [itemDetailsById, setItemDetailsById] = useState({});

  useEffect(() => {
    const missing = lines
      .map((l) => l.item)
      .filter((id) => id && !itemDetailsById[id]);
    if (missing.length === 0) return;
    let cancelled = false;
    (async () => {
      const fetched = await Promise.all(
        [...new Set(missing)].map((id) =>
          getItem(id)
            .then((detail) => [id, detail])
            .catch(() => [id, null])
        )
      );
      if (cancelled) return;
      setItemDetailsById((current) => {
        const next = { ...current };
        for (const [id, detail] of fetched) {
          if (detail) next[id] = detail;
        }
        return next;
      });
    })();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lines.map((l) => l.item).join(",")]);

  const lineStockInfos = useMemo(
    () => lines.map((line) => stockAvailabilityFor(line, form.warehouse, itemDetailsById)),
    [lines, form.warehouse, itemDetailsById]
  );
  const hasStockBlockingIssue = lineStockInfos.some(
    (info) => info && (info.status === "out_of_stock" || info.status === "insufficient")
  );
  // Pre-handover fix — unit-aware pricing (Problem 2). Informational
  // only — see costBasisFor's own docstring.
  const lineCostBases = useMemo(
    () => lines.map((line) => costBasisFor(line, itemDetailsById)),
    [lines, itemDetailsById]
  );

  useEffect(() => {
    (async () => {
      try {
        const [customersResult, itemsResult, warehousesResult] = await Promise.all([
          listCustomers({ page_size: 100, status: "active" }),
          listItems({ page_size: 200 }),
          listWarehouses({ page_size: 100 }),
        ]);
        setCustomers(customersResult?.results || []);
        setItems(itemsResult?.results || []);
        setWarehouses(warehousesResult?.results || []);
      } catch (err) {
        console.error("Couldn't load pickers for the sale form:", err);
      }
    })();
  }, []);

  const loadOrder = useCallback(async () => {
    setIsLoading(true);
    setFormError("");
    try {
      const order = await getSalesOrder(id);
      if (order.status === "cancelled") {
        setFormError("A cancelled sale cannot be edited.");
      }
      setSaleNumber(order.sale_number || "");
      setStatus(order.status);
      setForm({
        customerType: order.customer ? "registered" : "walk_in",
        customer: order.customer?.id || "",
        walk_in_customer_name: order.walk_in_customer_name || "",
        walk_in_customer_phone: order.walk_in_customer_phone || "",
        warehouse: order.warehouse || "",
        sale_date: order.sale_date || "",
        payment_terms: order.payment_terms || "cash",
        due_date: order.due_date || "",
        discount: String(order.discount ?? "0"),
        tax: String(order.tax ?? "0"),
        transport_charges: String(order.transport_charges ?? "0"),
        other_charges: String(order.other_charges ?? "0"),
        notes: order.notes || "",
        internal_remarks: order.internal_remarks || "",
      });
      setLines(
        (order.items || []).map((li) => ({
          item: li.item?.id || "",
          unit: li.unit || "",
          quantity_ordered: String(li.quantity_ordered),
          rate: String(li.rate),
          discount: String(li.discount),
          tax: String(li.tax),
        }))
      );
    } catch (err) {
      setFormError(getApiErrorMessage(err, "Couldn't load this sale."));
    } finally {
      setIsLoading(false);
    }
  }, [id]);

  useEffect(() => {
    if (isEditMode) loadOrder();
  }, [isEditMode, loadOrder]);

  // Pre-handover fix (Problem 4) — draft autosave, "New Sale" only
  // (matches the doc's own worked example exactly). Editing an
  // existing, already-created sale isn't the "lose unsaved work"
  // scenario the doc describes, so it's deliberately left untouched —
  // `enabled: !isEditMode` below means none of this runs in edit mode.
  const draftTitle =
    form.customerType === "registered"
      ? customers.find((c) => c.id === form.customer)?.name || "New sale"
      : form.walk_in_customer_name || "New sale";
  const isDraftDirty = useMemo(() => {
    const { sale_date: _emptyDate, ...emptyRest } = EMPTY_FORM;
    const { sale_date: _formDate, ...formRest } = form;
    const formChanged = JSON.stringify(formRest) !== JSON.stringify(emptyRest);
    const linesChanged = lines.some((l) => l.item || l.quantity_ordered || l.rate);
    return formChanged || linesChanged;
  }, [form, lines]);
  const draft = useDraftAutosave({
    module: "sales",
    formType: "new_sale",
    title: draftTitle,
    data: { form, lines },
    isDirty: isDraftDirty,
    enabled: !isEditMode,
  });

  /** DraftsPanel's "Continue" — restores the exact form state from a
   * previously-saved draft and binds future autosaves to that same
   * draft row (via draft.resumeFrom) instead of creating a second one. */
  function handleContinueDraft(pickedDraft) {
    if (pickedDraft.data?.form) setForm(pickedDraft.data.form);
    if (pickedDraft.data?.lines) setLines(pickedDraft.data.lines);
    draft.resumeFrom(pickedDraft);
  }

  // Per user request — editing a sale that's no longer a Draft is now
  // an Owner-Verified Sensitive Action rather than blocked outright
  // (see handleSubmit below). Reuses the same
  // useOwnerVerifiedAction/OwnerVerificationDialog pair already used
  // elsewhere in the ERP.
  const ownerVerification = useOwnerVerifiedAction();

  function updateLine(index, field, value) {
    setLines((current) => {
      const next = [...current];
      const previous = current[index];
      next[index] = { ...previous, [field]: value };

      if (field === "item") {
        // Pre-handover fix — switching the item on an existing line was
        // leaving the OLD item's rate sitting in the Rate field (the
        // rate was only auto-filled when empty, so once a rate existed
        // it silently stuck around and got misread as the new item's
        // price). Changing the item now always resets rate to the new
        // item's own selling_price and unit to the new item's own base
        // unit — a stale price/unit from a completely different item is
        // never useful to keep, unlike editing rate/unit on the SAME
        // item, which should stay freely editable.
        const picked = items.find((i) => i.id === value);
        next[index].rate = picked?.selling_price != null ? String(picked.selling_price) : "";
        next[index].unit = picked?.unit || "";
      } else if (field === "unit" && previous.item) {
        // Pre-handover fix — unit-aware pricing (Problem 2, "Selling
        // price conversion"). Changing the unit on a line that already
        // has a rate must re-express that SAME price in the new unit —
        // Rs 150/meter becomes Rs 1.5/centimetre, not a stale "150" that
        // silently now means Rs 150/centimetre (a 100x error). Only
        // converts when the old and new units are actually compatible
        // (same measurement family) and a numeric rate was actually
        // entered; otherwise leaves rate as-is for the person to fill in.
        const picked = items.find((i) => i.id === previous.item);
        const previousRate = Number(previous.rate);
        if (picked?.unit && previous.unit && previousRate > 0) {
          const converted = convertPriceBetweenUnits(picked.unit, previousRate, previous.unit, value);
          if (converted !== null) {
            next[index].rate = String(Number(converted.toFixed(6)));
          }
        }
      }
      return next;
    });
  }

  function addLine() {
    setLines((current) => [...current, { ...EMPTY_LINE }]);
  }

  function removeLine(index) {
    setLines((current) => current.filter((_, i) => i !== index));
  }

  const subtotal = useMemo(() => lines.reduce((sum, l) => sum + lineTotal(l), 0), [lines]);
  const grandTotal = useMemo(() => {
    const discount = Number(form.discount) || 0;
    const tax = Number(form.tax) || 0;
    const transport = Number(form.transport_charges) || 0;
    const other = Number(form.other_charges) || 0;
    return subtotal - discount + tax + transport + other;
  }, [subtotal, form.discount, form.tax, form.transport_charges, form.other_charges]);

  async function handleSubmit(event) {
    event.preventDefault();
    const validLines = lines.filter((l) => l.item && l.quantity_ordered && l.rate);
    const errors = validate(form, validLines);
    setFieldErrors(errors);
    if (Object.keys(errors).length > 0) return;

    // Pre-handover fix (Problem 1/2) — this is a client-side convenience
    // check only (uses whatever stock snapshot was last fetched); the
    // server (apps.sales.services.confirm_sale, row-locked) remains the
    // real, race-safe gate at confirm time. A still-Draft sale itself
    // has no stock effect either way, so this only blocks the obvious
    // "I can already see this won't fit" case rather than re-deriving
    // server validation logic on the client.
    if (hasStockBlockingIssue) {
      setFormError("One or more lines request more than the currently available stock. Fix the highlighted lines before saving.");
      return;
    }

    setFormError("");
    setIsSaving(true);
    try {
      const { customerType, customer, walk_in_customer_name, walk_in_customer_phone, ...rest } = form;
      const payload = {
        ...rest,
        customer: customerType === "registered" ? customer : null,
        walk_in_customer_name: customerType === "walk_in" ? walk_in_customer_name.trim() : "",
        walk_in_customer_phone: customerType === "walk_in" ? walk_in_customer_phone.trim() : "",
        due_date: form.due_date || null,
        items: validLines.map((l) => ({
          item: l.item,
          unit: l.unit || undefined,
          quantity_ordered: l.quantity_ordered,
          rate: l.rate,
          discount: l.discount || "0",
          tax: l.tax || "0",
        })),
      };
      const performSave = (config) =>
        isEditMode ? updateSalesOrder(id, payload, config) : createSalesOrder(payload, config);

      let saved;
      if (isEditMode && status !== "draft") {
        // Per user request — this sale has already been confirmed/
        // delivered/etc., so correcting a mistake in it now requires
        // Owner sign-off. `targetId` is left null here on purpose: the
        // exact binding string depends on server-side field validation
        // details the frontend can't reliably reproduce, so
        // useOwnerVerifiedAction instead reads it straight out of the
        // backend's own 403 response (same approach as the below-cost
        // sale confirmation flow).
        saved = await ownerVerification.run(
          "sale.edit_locked",
          null,
          "edit this sale, which is no longer a draft",
          performSave
        );
      } else {
        saved = await performSave({});
      }

      // Pre-handover fix (Problem 4) — the real Sale now exists; the
      // draft's job is done. Deliberately only reached AFTER the
      // create/update call above succeeds — if it throws, execution
      // never gets here and the draft is untouched (doc: "If
      // submission fails: KEEP THE DRAFT").
      if (!isEditMode) await draft.discard();
      showToast(isEditMode ? "Sale updated." : "Sale created.");
      navigate(`/sales/orders/${saved.id}`);
    } catch (err) {
      const message = getApiErrorMessage(err, "Couldn't save this sale.");
      setFormError(message);
      showToast(message, { variant: "error" });
      const apiFieldErrors = getApiFieldErrors(err);
      if (apiFieldErrors) setFieldErrors((current) => ({ ...current, ...apiFieldErrors }));
    } finally {
      setIsSaving(false);
    }
  }

  if (isLoading) {
    return (
      <div className="sales-order-form-page">
        <p>Loading...</p>
      </div>
    );
  }

  // Per user request — a sale that's left Draft is no longer blocked
  // from editing entirely; it just requires Owner verification (see
  // handleSubmit). Only a Cancelled sale is still fully locked — there
  // the backend itself rejects any edit outright, so there's no point
  // letting the form submit at all.
  const locked = isEditMode && status === "cancelled";
  const needsOwnerApproval = isEditMode && status !== "draft" && status !== "cancelled";

  return (
    <div className="sales-order-form-page">
      <div className="sales-order-form-page__header">
        <div>
          <h1 className="sales-order-form-page__title">
            {isEditMode ? `Edit ${saleNumber || "Sale"}` : "New Sale"}
          </h1>
          <p className="sales-order-form-page__subtitle">
            {isEditMode ? "Only Draft sales can be edited." : "Sales are created as a Draft — confirm when ready."}
          </p>
        </div>
        <Link to={isEditMode ? `/sales/orders/${id}` : "/sales/orders"} className="btn btn--secondary">
          Cancel
        </Link>
      </div>

      {!isEditMode && <DraftsPanel module="sales" formType="new_sale" onContinue={handleContinueDraft} />}

      {formError && <p className="sales-order-form-page__error">{formError}</p>}
      {needsOwnerApproval && (
        <p className="sales-order-form-page__warning">
          This sale has already been confirmed and is no longer a draft. Saving changes will
          require a verification code sent to the account Owner.
        </p>
      )}

      <form onSubmit={handleSubmit} className="sales-order-form-page__form">
        <fieldset disabled={locked} className="sales-order-form-page__fieldset">
          <div className="sales-order-form-page__grid">
            <div className="form-field form-field--span-2">
              <label>Customer</label>
              <div className="sales-order-form-page__customer-type">
                <button
                  type="button"
                  className={`sales-order-form-page__customer-type-btn${form.customerType === "registered" ? " sales-order-form-page__customer-type-btn--active" : ""}`}
                  onClick={() => setForm({ ...form, customerType: "registered" })}
                >
                  Registered Customer
                </button>
                <button
                  type="button"
                  className={`sales-order-form-page__customer-type-btn${form.customerType === "walk_in" ? " sales-order-form-page__customer-type-btn--active" : ""}`}
                  onClick={() => setForm({ ...form, customerType: "walk_in" })}
                >
                  Walk-in Customer
                </button>
              </div>

              {form.customerType === "registered" ? (
                <>
                  <select
                    id="customer"
                    className="form-select"
                    value={form.customer}
                    onChange={(e) => setForm({ ...form, customer: e.target.value })}
                  >
                    <option value="">Select a customer...</option>
                    {customers.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                  {fieldErrors.customer && <p className="form-field__error">{fieldErrors.customer}</p>}
                </>
              ) : (
                <div className="sales-order-form-page__walk-in-fields">
                  <input
                    type="text"
                    className="form-input"
                    placeholder="Walk-in customer name"
                    value={form.walk_in_customer_name}
                    onChange={(e) => setForm({ ...form, walk_in_customer_name: e.target.value })}
                  />
                  <input
                    type="text"
                    className="form-input"
                    placeholder="Phone (optional)"
                    value={form.walk_in_customer_phone}
                    onChange={(e) => setForm({ ...form, walk_in_customer_phone: e.target.value })}
                  />
                  {fieldErrors.walk_in_customer_name && (
                    <p className="form-field__error">{fieldErrors.walk_in_customer_name}</p>
                  )}
                </div>
              )}
            </div>

            <div className="form-field">
              <label htmlFor="warehouse">Warehouse</label>
              <select
                id="warehouse"
                className="form-select"
                value={form.warehouse}
                onChange={(e) => setForm({ ...form, warehouse: e.target.value })}
              >
                <option value="">Select a warehouse...</option>
                {warehouses.map((w) => (
                  <option key={w.id} value={w.id}>
                    {w.name}
                  </option>
                ))}
              </select>
              {fieldErrors.warehouse && <p className="form-field__error">{fieldErrors.warehouse}</p>}
            </div>

            <div className="form-field">
              <label htmlFor="sale_date">Sale Date</label>
              <input
                id="sale_date"
                type="date"
                className="form-input"
                value={form.sale_date}
                onChange={(e) => setForm({ ...form, sale_date: e.target.value })}
              />
              {fieldErrors.sale_date && <p className="form-field__error">{fieldErrors.sale_date}</p>}
            </div>

            <div className="form-field">
              <label htmlFor="payment_terms">Payment Terms</label>
              <select
                id="payment_terms"
                className="form-select"
                value={form.payment_terms}
                onChange={(e) => setForm({ ...form, payment_terms: e.target.value })}
              >
                {PAYMENT_TERMS_OPTIONS.map((opt) => (
                  <option key={opt.value} value={opt.value}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-field">
              <label htmlFor="due_date">Due Date</label>
              <input
                id="due_date"
                type="date"
                className="form-input"
                value={form.due_date}
                onChange={(e) => setForm({ ...form, due_date: e.target.value })}
              />
            </div>
          </div>

          <h2 className="sales-order-form-page__section-title">Items</h2>
          {fieldErrors.items && <p className="sales-order-form-page__error">{fieldErrors.items}</p>}

          <div className="sales-order-form-page__lines-wrap">
            <table className="sales-order-form-page__lines-table">
              <thead>
                <tr>
                  <th>Item</th>
                  <th>Unit</th>
                  <th>Qty</th>
                  <th>Rate (Rs/unit)</th>
                  <th>Discount</th>
                  <th>Tax</th>
                  <th>Line Total</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {lines.map((line, index) => (
                  <tr key={index}>
                    <td data-label="Item">
                      <select
                        className="form-select"
                        value={line.item}
                        onChange={(e) => updateLine(index, "item", e.target.value)}
                      >
                        <option value="">Select item...</option>
                        {items.map((i) => (
                          <option key={i.id} value={i.id}>
                            {i.name}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td data-label="Unit">
                      <select
                        className="form-select"
                        value={line.unit}
                        onChange={(e) => updateLine(index, "unit", e.target.value)}
                      >
                        <option value="">--</option>
                        {/* Pre-handover fix — Unit-of-Measurement families.
                            Filtered to units compatible with this line's
                            selected item (same measurement family). */}
                        {unitOptionsForItem(items.find((i) => i.id === line.item)).map((opt) => (
                          <option key={opt.value} value={opt.value}>
                            {opt.label}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td className="sales-order-form-page__qty-cell" data-label="Qty">
                      <input
                        type="number"
                        min="0"
                        step="0.001"
                        className="form-input"
                        value={line.quantity_ordered}
                        onChange={(e) => updateLine(index, "quantity_ordered", e.target.value)}
                      />
                      {/* Pre-handover fix (Problem 1/2) — live preview only;
                          apps.sales.services.confirm_sale re-checks this
                          server-side, row-locked, at confirm time regardless. */}
                      {(() => {
                        const info = lineStockInfos[index];
                        if (!info) return null;
                        if (info.loading) {
                          return <div className="sales-order-form-page__stock-note">Checking stock…</div>;
                        }
                        if (info.unresolvedUnit) {
                          return (
                            <div className="sales-order-form-page__stock-note">
                              Stock preview unavailable for this unit — checked on save.
                            </div>
                          );
                        }
                        if (info.status === "out_of_stock") {
                          return (
                            <div className="sales-order-form-page__stock-note sales-order-form-page__stock-note--error">
                              Out of Stock — none currently available.
                            </div>
                          );
                        }
                        if (info.status === "insufficient") {
                          return (
                            <div className="sales-order-form-page__stock-note sales-order-form-page__stock-note--error">
                              Insufficient Stock. Available: {info.available} {info.unit} · Requested:{" "}
                              {info.requested} {info.unit} · Shortage: {info.shortage} {info.unit}
                            </div>
                          );
                        }
                        if (info.status === "ok") {
                          return (
                            <div className="sales-order-form-page__stock-note">
                              Available: {info.available} {info.unit}
                            </div>
                          );
                        }
                        return null;
                      })()}
                      {/* Pre-handover fix — unit-aware pricing (Problem 2).
                          Purely informational cost-basis preview, kept
                          visually distinct from the selling price the
                          person is typing in the Rate column below — see
                          costBasisFor's own docstring for why these must
                          never be conflated. */}
                      {(() => {
                        const cost = lineCostBases[index];
                        if (!cost) return null;
                        return (
                          <div className="sales-order-form-page__stock-note sales-order-form-page__cost-basis-note">
                            Inventory cost: {formatUnitPrice(cost.costPerUnit, cost.unit)} · Total:{" "}
                            {formatCurrency(cost.total)}
                          </div>
                        );
                      })()}
                    </td>
                    <td data-label="Rate (Rs/unit)">
                      <input
                        type="number"
                        min="0"
                        step="0.01"
                        className="form-input"
                        value={line.rate}
                        onChange={(e) => updateLine(index, "rate", e.target.value)}
                        placeholder={line.unit ? `Rs / ${line.unit}` : "Rate"}
                      />
                      {/* Pre-handover fix — unit-aware pricing. The price
                          unit must always be explicit (module brief) —
                          this makes clear that changing Unit above does
                          NOT auto-convert whatever number is already
                          typed here; it's a fresh price-per-that-unit. */}
                      {line.unit && (
                        <div className="sales-order-form-page__stock-note">per {line.unit}</div>
                      )}
                    </td>
                    <td data-label="Discount">
                      <input
                        type="number"
                        min="0"
                        step="0.01"
                        className="form-input"
                        value={line.discount}
                        onChange={(e) => updateLine(index, "discount", e.target.value)}
                      />
                    </td>
                    <td data-label="Tax">
                      <input
                        type="number"
                        min="0"
                        step="0.01"
                        className="form-input"
                        value={line.tax}
                        onChange={(e) => updateLine(index, "tax", e.target.value)}
                      />
                    </td>
                    <td className="sales-order-form-page__line-total" data-label="Line Total">{formatCurrency(lineTotal(line))}</td>
                    <td className="sales-order-form-page__remove-cell">
                      {lines.length > 1 && (
                        <button
                          type="button"
                          className="sales-order-form-page__remove-line"
                          aria-label="Remove line"
                          onClick={() => removeLine(index)}
                        >
                          <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
                            <path d="M5.5 5.5l9 9M14.5 5.5l-9 9" strokeLinecap="round" />
                          </svg>
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <button type="button" className="btn btn--secondary btn--sm" onClick={addLine}>
            + Add Item
          </button>

          <h2 className="sales-order-form-page__section-title">Charges</h2>
          <div className="sales-order-form-page__grid sales-order-form-page__grid--charges">
            <div className="form-field">
              <label htmlFor="discount">Discount</label>
              <input
                id="discount"
                type="number"
                min="0"
                step="0.01"
                className="form-input"
                value={form.discount}
                onChange={(e) => setForm({ ...form, discount: e.target.value })}
              />
            </div>
            <div className="form-field">
              <label htmlFor="tax">Tax</label>
              <input
                id="tax"
                type="number"
                min="0"
                step="0.01"
                className="form-input"
                value={form.tax}
                onChange={(e) => setForm({ ...form, tax: e.target.value })}
              />
            </div>
            <div className="form-field">
              <label htmlFor="transport_charges">Transport</label>
              <input
                id="transport_charges"
                type="number"
                min="0"
                step="0.01"
                className="form-input"
                value={form.transport_charges}
                onChange={(e) => setForm({ ...form, transport_charges: e.target.value })}
              />
            </div>
            <div className="form-field">
              <label htmlFor="other_charges">Other</label>
              <input
                id="other_charges"
                type="number"
                min="0"
                step="0.01"
                className="form-input"
                value={form.other_charges}
                onChange={(e) => setForm({ ...form, other_charges: e.target.value })}
              />
            </div>
          </div>

          <div className="sales-order-form-page__totals">
            <span>Subtotal: {formatCurrency(subtotal)}</span>
            <strong>Grand Total: {formatCurrency(grandTotal)}</strong>
          </div>

          <div className="form-field">
            <label htmlFor="notes">Notes (shown on invoice)</label>
            <textarea
              id="notes"
              className="form-textarea"
              rows={2}
              value={form.notes}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
            />
          </div>

          <div className="form-field">
            <label htmlFor="internal_remarks">Internal Remarks (staff only)</label>
            <textarea
              id="internal_remarks"
              className="form-textarea"
              rows={2}
              value={form.internal_remarks}
              onChange={(e) => setForm({ ...form, internal_remarks: e.target.value })}
            />
          </div>
        </fieldset>

        {!locked && (
          <div className="sales-order-form-page__actions">
            <button type="submit" className="btn btn--primary btn--form-submit" disabled={isSaving}>
              {isSaving ? "Saving..." : isEditMode ? "Save Changes" : "Create Draft Sale"}
            </button>
          </div>
        )}
      </form>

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
