import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { createCustomer, getCustomer, updateCustomer } from "../../api/customersService.js";
import { getApiErrorMessage, getApiFieldErrors } from "../../utils/apiError.js";
import useDraftAutosave from "../../hooks/useDraftAutosave.js";
import DraftsPanel from "../../components/drafts/DraftsPanel.jsx";
import { useToast } from "../../context/ToastContext.jsx";
import "./CustomerFormPage.css";

const EMPTY_FORM = {
  name: "",
  customer_type: "individual",
  company_name: "",
  phone: "",
  alternate_phone: "",
  whatsapp: "",
  email: "",
  cnic: "",
  ntn: "",
  city: "",
  province: "",
  postal_code: "",
  address: "",
  category: "retail",
  payment_terms: "cash",
  credit_limit: "0",
  is_active: true,
  opening_balance: "0",
  opening_balance_type: "receivable",
  notes: "",
};

/**
 * Client-side checks catch obvious mistakes before a round trip; the
 * server-side validators in apps/customers/serializers.py remain the
 * source of truth (phone uniqueness, etc.) and their errors are shown
 * per-field via fieldErrors below regardless of what this function
 * finds. Deliberately no cross-field check comparing opening_balance
 * against credit_limit — see serializers.py's note on why those are
 * unrelated concepts; a customer can legitimately already owe more than
 * a newly-assigned credit limit.
 */
function validate(form) {
  const errors = {};
  if (!form.name.trim()) errors.name = "Name is required.";
  if (!form.phone.trim()) {
    errors.phone = "Phone number is required.";
  } else if (!/^\+?[0-9\-\s]{7,20}$/.test(form.phone.trim())) {
    errors.phone = "Enter a valid phone number.";
  }
  if (form.alternate_phone && !/^\+?[0-9\-\s]{7,20}$/.test(form.alternate_phone.trim())) {
    errors.alternate_phone = "Enter a valid phone number.";
  }
  if (form.whatsapp && !/^\+?[0-9\-\s]{7,20}$/.test(form.whatsapp.trim())) {
    errors.whatsapp = "Enter a valid phone number.";
  }
  if (form.email && !/^\S+@\S+\.\S+$/.test(form.email)) {
    errors.email = "Enter a valid email address.";
  }
  if (Number(form.credit_limit) < 0) errors.credit_limit = "Cannot be negative.";
  if (Number(form.opening_balance) < 0) errors.opening_balance = "Cannot be negative.";
  return errors;
}

export default function CustomerFormPage() {
  const { id } = useParams();
  const isEditMode = Boolean(id);
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [form, setForm] = useState(EMPTY_FORM);
  const [customerCode, setCustomerCode] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [isLoading, setIsLoading] = useState(isEditMode);
  const [isSaving, setIsSaving] = useState(false);

  const loadCustomer = useCallback(async () => {
    setIsLoading(true);
    setFormError("");
    try {
      const customer = await getCustomer(id);
      setCustomerCode(customer.customer_code || "");
      const loadedForm = {
        name: customer.name || "",
        customer_type: customer.customer_type || "individual",
        company_name: customer.company_name || "",
        phone: customer.phone || "",
        alternate_phone: customer.alternate_phone || "",
        whatsapp: customer.whatsapp || "",
        email: customer.email || "",
        cnic: customer.cnic || "",
        ntn: customer.ntn || "",
        city: customer.city || "",
        province: customer.province || "",
        postal_code: customer.postal_code || "",
        address: customer.address || "",
        category: customer.category || "retail",
        payment_terms: customer.payment_terms || "cash",
        credit_limit: String(customer.credit_limit ?? "0"),
        is_active: customer.is_active,
        opening_balance: String(customer.opening_balance ?? "0"),
        opening_balance_type: customer.opening_balance_type || "receivable",
        notes: customer.notes || "",
      };
      setForm(loadedForm);
      // Pre-handover fix (Problem 4) — the just-LOADED record is this
      // edit form's "nothing changed yet" baseline (as opposed to
      // EMPTY_FORM, which is only right for the create case) — see
      // isDraftDirty below.
      baselineFormRef.current = loadedForm;
    } catch (err) {
      setFormError(getApiErrorMessage(err, "Couldn't load this customer."));
    } finally {
      setIsLoading(false);
    }
  }, [id]);

  useEffect(() => {
    if (isEditMode) loadCustomer();
  }, [isEditMode, loadCustomer]);

  // Pre-handover fix (Problem 4) — draft autosave for BOTH "Add
  // Customer" and "Edit Customer" (the doc explicitly lists "Add/Edit
  // Customer" as needing drafts, unlike Sales/Purchases which the doc
  // only shows a create-form example for). `formType`/`recordId`
  // together distinguish a brand-new-customer draft from a
  // resuming-an-edit-of-customer-X draft, so DraftsPanel below only
  // ever offers to continue the right one.
  const baselineFormRef = useRef(EMPTY_FORM);
  const draftFormType = isEditMode ? "edit_customer" : "new_customer";
  const isDraftDirty = useMemo(
    () => JSON.stringify(form) !== JSON.stringify(baselineFormRef.current),
    [form]
  );
  const draft = useDraftAutosave({
    module: "customers",
    formType: draftFormType,
    recordId: isEditMode ? id : "",
    title: form.name || form.company_name || "New customer",
    data: { form },
    isDirty: isDraftDirty,
    enabled: !isLoading,
  });

  function handleContinueDraft(pickedDraft) {
    if (pickedDraft.data?.form) setForm(pickedDraft.data.form);
    draft.resumeFrom(pickedDraft);
  }

  function updateField(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
    setFieldErrors((current) => ({ ...current, [field]: undefined }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setFormError("");

    const clientErrors = validate(form);
    if (Object.keys(clientErrors).length > 0) {
      setFieldErrors(clientErrors);
      return;
    }

    setIsSaving(true);
    const payload = {
      ...form,
      credit_limit: form.credit_limit || "0",
      opening_balance: form.opening_balance || "0",
      email: form.email || null,
    };

    try {
      const saved = isEditMode ? await updateCustomer(id, payload) : await createCustomer(payload);
      // Pre-handover fix (Problem 4) — only reached once the save
      // actually succeeds; a failed save leaves the draft untouched.
      await draft.discard();
      showToast(isEditMode ? "Customer updated." : "Customer created.");
      navigate(`/customers/${saved.id}`);
    } catch (err) {
      const message = getApiErrorMessage(err, "Couldn't save this customer.");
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
      <div className="customer-form-page">
        <p className="customer-form-page__loading">Loading customer...</p>
      </div>
    );
  }

  return (
    <div className="customer-form-page">
      <div className="customer-form-page__header">
        <div>
          <p className="customer-form-page__breadcrumb">
            <Link to="/customers">Customers</Link> / {isEditMode ? "Edit" : "New"}
          </p>
          <h1 className="customer-form-page__title">{isEditMode ? "Edit Customer" : "Add Customer"}</h1>
        </div>
        {isEditMode && customerCode && (
          <span className="customer-form-page__code-badge">{customerCode}</span>
        )}
      </div>

      <DraftsPanel
        module="customers"
        formType={draftFormType}
        recordId={isEditMode ? id : ""}
        onContinue={handleContinueDraft}
      />

      <form className="customer-form-page__card" onSubmit={handleSubmit} noValidate>
        {formError && <p className="customer-form-page__form-error">{formError}</p>}

        <h2 className="customer-form-page__section-title">Customer Information</h2>
        <div className="form-grid">
          <div className={`form-field ${fieldErrors.name ? "form-field--invalid" : ""}`}>
            <label className="form-field__label" htmlFor="name">
              Name *
            </label>
            <input
              id="name"
              className="form-input"
              value={form.name}
              onChange={(event) => updateField("name", event.target.value)}
              disabled={isSaving}
            />
            {fieldErrors.name && <span className="form-field__error">{fieldErrors.name}</span>}
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="customer_type">
              Customer Type
            </label>
            <select
              id="customer_type"
              className="form-select"
              value={form.customer_type}
              onChange={(event) => updateField("customer_type", event.target.value)}
              disabled={isSaving}
            >
              <option value="individual">Individual</option>
              <option value="business">Business</option>
            </select>
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="company_name">
              Company / Business Name
            </label>
            <input
              id="company_name"
              className="form-input"
              value={form.company_name}
              onChange={(event) => updateField("company_name", event.target.value)}
              disabled={isSaving}
              placeholder="Relevant if Customer Type is Business"
            />
          </div>

          <div className={`form-field ${fieldErrors.phone ? "form-field--invalid" : ""}`}>
            <label className="form-field__label" htmlFor="phone">
              Phone *
            </label>
            <input
              id="phone"
              className="form-input"
              value={form.phone}
              onChange={(event) => updateField("phone", event.target.value)}
              disabled={isSaving}
              placeholder="03001234567"
            />
            {fieldErrors.phone && <span className="form-field__error">{fieldErrors.phone}</span>}
          </div>

          <div className={`form-field ${fieldErrors.alternate_phone ? "form-field--invalid" : ""}`}>
            <label className="form-field__label" htmlFor="alternate_phone">
              Alternate Phone
            </label>
            <input
              id="alternate_phone"
              className="form-input"
              value={form.alternate_phone}
              onChange={(event) => updateField("alternate_phone", event.target.value)}
              disabled={isSaving}
            />
            {fieldErrors.alternate_phone && (
              <span className="form-field__error">{fieldErrors.alternate_phone}</span>
            )}
          </div>

          <div className={`form-field ${fieldErrors.whatsapp ? "form-field--invalid" : ""}`}>
            <label className="form-field__label" htmlFor="whatsapp">
              WhatsApp
            </label>
            <input
              id="whatsapp"
              className="form-input"
              value={form.whatsapp}
              onChange={(event) => updateField("whatsapp", event.target.value)}
              disabled={isSaving}
            />
            {fieldErrors.whatsapp && <span className="form-field__error">{fieldErrors.whatsapp}</span>}
          </div>

          <div className={`form-field ${fieldErrors.email ? "form-field--invalid" : ""}`}>
            <label className="form-field__label" htmlFor="email">
              Email
            </label>
            <input
              id="email"
              type="email"
              className="form-input"
              value={form.email}
              onChange={(event) => updateField("email", event.target.value)}
              disabled={isSaving}
            />
            {fieldErrors.email && <span className="form-field__error">{fieldErrors.email}</span>}
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="cnic">
              CNIC
            </label>
            <input
              id="cnic"
              className="form-input"
              value={form.cnic}
              onChange={(event) => updateField("cnic", event.target.value)}
              disabled={isSaving}
            />
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="ntn">
              NTN
            </label>
            <input
              id="ntn"
              className="form-input"
              value={form.ntn}
              onChange={(event) => updateField("ntn", event.target.value)}
              disabled={isSaving}
            />
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="city">
              City
            </label>
            <input
              id="city"
              className="form-input"
              value={form.city}
              onChange={(event) => updateField("city", event.target.value)}
              disabled={isSaving}
            />
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="province">
              Province
            </label>
            <input
              id="province"
              className="form-input"
              value={form.province}
              onChange={(event) => updateField("province", event.target.value)}
              disabled={isSaving}
            />
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="postal_code">
              Postal Code
            </label>
            <input
              id="postal_code"
              className="form-input"
              value={form.postal_code}
              onChange={(event) => updateField("postal_code", event.target.value)}
              disabled={isSaving}
            />
          </div>

          <div className="form-field form-field--span-2">
            <label className="form-field__label" htmlFor="address">
              Address
            </label>
            <textarea
              id="address"
              className="form-textarea"
              value={form.address}
              onChange={(event) => updateField("address", event.target.value)}
              disabled={isSaving}
            />
          </div>
        </div>

        <h2 className="customer-form-page__section-title">Business Information</h2>
        <div className="form-grid">
          <div className="form-field">
            <label className="form-field__label" htmlFor="category">
              Category
            </label>
            <select
              id="category"
              className="form-select"
              value={form.category}
              onChange={(event) => updateField("category", event.target.value)}
              disabled={isSaving}
            >
              <option value="retail">Retail</option>
              <option value="wholesale">Wholesale</option>
              <option value="distributor">Distributor</option>
              <option value="contractor">Contractor</option>
              <option value="corporate">Corporate</option>
              <option value="other">Other</option>
            </select>
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="payment_terms">
              Payment Terms
            </label>
            <select
              id="payment_terms"
              className="form-select"
              value={form.payment_terms}
              onChange={(event) => updateField("payment_terms", event.target.value)}
              disabled={isSaving}
            >
              <option value="cash">Cash</option>
              <option value="due_on_receipt">Due on Receipt</option>
              <option value="net_7">7 Days</option>
              <option value="net_15">15 Days</option>
              <option value="net_30">30 Days</option>
              <option value="net_60">60 Days</option>
            </select>
          </div>

          <div className={`form-field ${fieldErrors.credit_limit ? "form-field--invalid" : ""}`}>
            <label className="form-field__label" htmlFor="credit_limit">
              Credit Limit (PKR)
            </label>
            <input
              id="credit_limit"
              type="number"
              min="0"
              step="0.01"
              className="form-input"
              value={form.credit_limit}
              onChange={(event) => updateField("credit_limit", event.target.value)}
              disabled={isSaving}
            />
            {fieldErrors.credit_limit && (
              <span className="form-field__error">{fieldErrors.credit_limit}</span>
            )}
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="is_active">
              Status
            </label>
            <select
              id="is_active"
              className="form-select"
              value={form.is_active ? "active" : "inactive"}
              onChange={(event) => updateField("is_active", event.target.value === "active")}
              disabled={isSaving}
            >
              <option value="active">Active</option>
              <option value="inactive">Inactive</option>
            </select>
          </div>
        </div>

        <h2 className="customer-form-page__section-title">Opening Account</h2>
        <div className="form-grid">
          <div className={`form-field ${fieldErrors.opening_balance ? "form-field--invalid" : ""}`}>
            <label className="form-field__label" htmlFor="opening_balance">
              Opening Balance (PKR)
            </label>
            <input
              id="opening_balance"
              type="number"
              min="0"
              step="0.01"
              className="form-input"
              value={form.opening_balance}
              onChange={(event) => updateField("opening_balance", event.target.value)}
              disabled={isSaving}
            />
            {fieldErrors.opening_balance && (
              <span className="form-field__error">{fieldErrors.opening_balance}</span>
            )}
            <span className="form-field__hint">The customer's real starting balance when added to the ERP.</span>
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="opening_balance_type">
              Balance Type
            </label>
            <select
              id="opening_balance_type"
              className="form-select"
              value={form.opening_balance_type}
              onChange={(event) => updateField("opening_balance_type", event.target.value)}
              disabled={isSaving}
            >
              <option value="receivable">Receivable (customer owes this)</option>
              <option value="advance">Advance (customer pre-paid this)</option>
            </select>
          </div>
        </div>

        <h2 className="customer-form-page__section-title">Additional</h2>
        <div className="form-grid">
          <div className="form-field form-field--span-2">
            <label className="form-field__label" htmlFor="notes">
              Notes
            </label>
            <textarea
              id="notes"
              className="form-textarea"
              value={form.notes}
              onChange={(event) => updateField("notes", event.target.value)}
              disabled={isSaving}
            />
          </div>
        </div>

        <div className="customer-form-page__actions">
          <button
            type="button"
            className="btn btn--secondary"
            onClick={() => navigate(-1)}
            disabled={isSaving}
          >
            Cancel
          </button>
          <button type="submit" className="btn btn--primary btn--form-submit" disabled={isSaving}>
            {isSaving ? "Saving..." : isEditMode ? "Save Changes" : "Add Customer"}
          </button>
        </div>
      </form>
    </div>
  );
}
