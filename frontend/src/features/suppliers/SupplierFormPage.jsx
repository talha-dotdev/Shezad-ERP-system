import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  createSupplier,
  createSupplierCategory,
  getSupplier,
  listSupplierCategories,
  updateSupplier,
} from "../../api/suppliersService.js";
import { getApiErrorMessage, getApiFieldErrors } from "../../utils/apiError.js";
import { useAuth } from "../../context/AuthContext.jsx";
import { useToast } from "../../context/ToastContext.jsx";
import useDraftAutosave from "../../hooks/useDraftAutosave.js";
import DraftsPanel from "../../components/drafts/DraftsPanel.jsx";
import "./SupplierFormPage.css";

const EMPTY_FORM = {
  company_name: "",
  contact_person: "",
  business_type: "individual",
  category: "",
  mobile_primary: "",
  mobile_whatsapp: "",
  email: "",
  country: "Pakistan",
  province: "",
  city: "",
  postal_code: "",
  full_address: "",
  pickup_location: "",
  ntn_number: "",
  cnic: "",
  license_number: "",
  status: "active",
  rating: "0",
  preferred_material_grade: "",
  contract_type: "spot_buy",
  transport_charge_policy: "supplier_pays",
  default_transporter: "",
  vehicle_number: "",
  weighbridge_preference: "our_weighbridge",
  avg_moisture_deduction: "0",
  quality_notes: "",
  // Financial — only sent when the user can see/edit them (see canEditFinancials)
  credit_limit: "0",
  opening_balance: "0",
  payment_terms_days: "0",
  preferred_payment_method: "bank_transfer",
  preferred_currency: "PKR",
  bank_name: "",
  bank_account_no: "",
  iban: "",
  is_tax_deductible: true,
  tax_rate: "0",
  internal_notes: "",
  remarks: "",
};

/**
 * Client-side checks catch obvious mistakes before a round trip; the
 * server-side validators in apps/suppliers/serializers.py
 * (SupplierCreateUpdateSerializer) remain the source of truth — their
 * errors are shown per-field via fieldErrors regardless of what this
 * function finds.
 */
function validate(form) {
  const errors = {};
  if (!form.company_name.trim()) errors.company_name = "Company name is required.";
  if (!form.mobile_primary.trim()) {
    errors.mobile_primary = "Primary mobile number is required.";
  } else if (!/^\+?[0-9\-\s]{7,20}$/.test(form.mobile_primary.trim())) {
    errors.mobile_primary = "Enter a valid phone number.";
  }
  if (form.mobile_whatsapp && !/^\+?[0-9\-\s]{7,20}$/.test(form.mobile_whatsapp.trim())) {
    errors.mobile_whatsapp = "Enter a valid phone number.";
  }
  if (form.email && !/^\S+@\S+\.\S+$/.test(form.email)) {
    errors.email = "Enter a valid email address.";
  }
  if (Number(form.credit_limit) < 0) errors.credit_limit = "Cannot be negative.";
  if (Number(form.opening_balance) < 0) errors.opening_balance = "Cannot be negative.";
  if (Number(form.rating) < 0 || Number(form.rating) > 5) errors.rating = "Rating must be between 0 and 5.";
  return errors;
}

export default function SupplierFormPage() {
  const { id } = useParams();
  const isEditMode = Boolean(id);
  const navigate = useNavigate();
  const { hasPermission } = useAuth();
  const { showToast } = useToast();
  const canEditFinancials = hasPermission("supplier.modify_financials");

  const [form, setForm] = useState(EMPTY_FORM);
  const [supplierCode, setSupplierCode] = useState("");
  const [categories, setCategories] = useState([]);
  const [fieldErrors, setFieldErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [isLoading, setIsLoading] = useState(isEditMode);
  const [isSaving, setIsSaving] = useState(false);

  // Quick "add category" — the Supplier Category dropdown had no way to
  // populate itself: apps/suppliers/serializers.py + views.py already
  // expose full CRUD for SupplierCategory, but no screen in the frontend
  // ever called createSupplierCategory. That's the actual reason new
  // categories never "appeared" — there was nowhere to create one, so
  // the dropdown/filter stayed empty. This adds the smallest possible
  // creation UI (inline, next to the existing dropdown) rather than a
  // new categories management screen.
  const [isAddingCategory, setIsAddingCategory] = useState(false);
  const [newCategoryName, setNewCategoryName] = useState("");
  const [newCategoryCode, setNewCategoryCode] = useState("");
  const [categoryError, setCategoryError] = useState("");
  const [isSavingCategory, setIsSavingCategory] = useState(false);

  const refreshCategories = useCallback(() => {
    return listSupplierCategories({ page_size: 100, is_active: true })
      .then((result) => setCategories(result.results || []))
      .catch(() => setCategories([]));
  }, []);

  useEffect(() => {
    refreshCategories();
  }, [refreshCategories]);

  async function handleCreateCategory(event) {
    event.preventDefault();
    if (!newCategoryName.trim() || !newCategoryCode.trim()) {
      setCategoryError("Name and code are required.");
      return;
    }
    setCategoryError("");
    setIsSavingCategory(true);
    try {
      const created = await createSupplierCategory({
        name: newCategoryName.trim(),
        code: newCategoryCode.trim(),
      });
      await refreshCategories();
      updateField("category", created.id);
      setNewCategoryName("");
      setNewCategoryCode("");
      setIsAddingCategory(false);
      showToast("Supplier category created.");
    } catch (err) {
      setCategoryError(getApiErrorMessage(err, "Couldn't create this category."));
    } finally {
      setIsSavingCategory(false);
    }
  }

  const loadSupplier = useCallback(async () => {
    setIsLoading(true);
    setFormError("");
    try {
      const supplier = await getSupplier(id);
      setSupplierCode(supplier.supplier_code || "");
      const loadedForm = {
        company_name: supplier.company_name || "",
        contact_person: supplier.contact_person || "",
        business_type: supplier.business_type || "individual",
        category: supplier.category || "",
        mobile_primary: supplier.mobile_primary || "",
        mobile_whatsapp: supplier.mobile_whatsapp || "",
        email: supplier.email || "",
        country: supplier.country || "Pakistan",
        province: supplier.province || "",
        city: supplier.city || "",
        postal_code: supplier.postal_code || "",
        full_address: supplier.full_address || "",
        pickup_location: supplier.pickup_location || "",
        ntn_number: supplier.ntn_number || "",
        cnic: supplier.cnic || "",
        license_number: supplier.license_number || "",
        status: supplier.status === "blocked" ? "active" : supplier.status || "active",
        rating: String(supplier.rating ?? "0"),
        preferred_material_grade: supplier.preferred_material_grade || "",
        contract_type: supplier.contract_type || "spot_buy",
        transport_charge_policy: supplier.transport_charge_policy || "supplier_pays",
        default_transporter: supplier.default_transporter || "",
        vehicle_number: supplier.vehicle_number || "",
        weighbridge_preference: supplier.weighbridge_preference || "our_weighbridge",
        avg_moisture_deduction: String(supplier.avg_moisture_deduction ?? "0"),
        quality_notes: supplier.quality_notes || "",
        credit_limit: String(supplier.credit_limit ?? "0"),
        opening_balance: String(supplier.opening_balance ?? "0"),
        payment_terms_days: String(supplier.payment_terms_days ?? "0"),
        preferred_payment_method: supplier.preferred_payment_method || "bank_transfer",
        preferred_currency: supplier.preferred_currency || "PKR",
        bank_name: supplier.bank_name || "",
        bank_account_no: supplier.bank_account_no || "",
        iban: supplier.iban || "",
        is_tax_deductible: supplier.is_tax_deductible ?? true,
        tax_rate: String(supplier.tax_rate ?? "0"),
        internal_notes: supplier.internal_notes || "",
        remarks: supplier.remarks || "",
      };
      setForm(loadedForm);
      // Pre-handover fix (Problem 4) — see CustomerFormPage.jsx for the
      // identical pattern/reasoning.
      baselineFormRef.current = loadedForm;
    } catch (err) {
      setFormError(getApiErrorMessage(err, "Couldn't load this supplier."));
    } finally {
      setIsLoading(false);
    }
  }, [id]);

  useEffect(() => {
    if (isEditMode) loadSupplier();
  }, [isEditMode, loadSupplier]);

  // Pre-handover fix (Problem 4) — draft autosave for both Add/Edit
  // Supplier (doc explicitly lists "SUPPLIERS: Add/Edit Supplier"). See
  // CustomerFormPage.jsx for the identical pattern this mirrors.
  const baselineFormRef = useRef(EMPTY_FORM);
  const draftFormType = isEditMode ? "edit_supplier" : "new_supplier";
  const isDraftDirty = useMemo(
    () => JSON.stringify(form) !== JSON.stringify(baselineFormRef.current),
    [form]
  );
  const draft = useDraftAutosave({
    module: "suppliers",
    formType: draftFormType,
    recordId: isEditMode ? id : "",
    title: form.company_name || form.contact_person || "New supplier",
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

    // Note: status here is intentionally limited to active/inactive —
    // setting 'blocked' requires a reason and goes through the dedicated
    // block action (supplier.block permission), not a plain field edit.
    // See SuppliersListPage's block/unblock flow.
    const payload = {
      ...form,
      category: form.category || null,
      email: form.email || null,
      rating: form.rating || "0",
      avg_moisture_deduction: form.avg_moisture_deduction || "0",
    };

    // Financial fields are only sent by users who can see them, so a
    // viewer without supplier.modify_financials can never silently wipe
    // credit_limit/opening_balance/etc. back to defaults by submitting
    // the form without those inputs ever having been rendered.
    if (!canEditFinancials) {
      delete payload.credit_limit;
      delete payload.opening_balance;
      delete payload.payment_terms_days;
      delete payload.preferred_payment_method;
      delete payload.preferred_currency;
      delete payload.bank_name;
      delete payload.bank_account_no;
      delete payload.iban;
      delete payload.is_tax_deductible;
      delete payload.tax_rate;
    } else {
      payload.credit_limit = payload.credit_limit || "0";
      payload.opening_balance = payload.opening_balance || "0";
      payload.tax_rate = payload.tax_rate || "0";
    }

    try {
      const saved = isEditMode ? await updateSupplier(id, payload) : await createSupplier(payload);
      showToast(isEditMode ? "Supplier updated." : "Supplier created.");
      await draft.discard();
      navigate(`/suppliers/${saved.id}`);
    } catch (err) {
      const message = getApiErrorMessage(err, "Couldn't save this supplier.");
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
      <div className="supplier-form-page">
        <p className="supplier-form-page__loading">Loading supplier...</p>
      </div>
    );
  }

  return (
    <div className="supplier-form-page">
      <div className="supplier-form-page__header">
        <div>
          <p className="supplier-form-page__breadcrumb">
            <Link to="/suppliers">Suppliers</Link> / {isEditMode ? "Edit" : "New"}
          </p>
          <h1 className="supplier-form-page__title">{isEditMode ? "Edit Supplier" : "Add Supplier"}</h1>
        </div>
        {isEditMode && supplierCode && (
          <span className="supplier-form-page__code-badge">{supplierCode}</span>
        )}
      </div>

      <DraftsPanel
        module="suppliers"
        formType={draftFormType}
        recordId={isEditMode ? id : ""}
        onContinue={handleContinueDraft}
      />

      <form className="supplier-form-page__card" onSubmit={handleSubmit} noValidate>
        {formError && <p className="supplier-form-page__form-error">{formError}</p>}

        <h2 className="supplier-form-page__section-title">Basic Information</h2>
        <div className="form-grid">
          <div className={`form-field ${fieldErrors.company_name ? "form-field--invalid" : ""}`}>
            <label className="form-field__label" htmlFor="company_name">
              Company Name *
            </label>
            <input
              id="company_name"
              className="form-input"
              value={form.company_name}
              onChange={(event) => updateField("company_name", event.target.value)}
              disabled={isSaving}
            />
            {fieldErrors.company_name && <span className="form-field__error">{fieldErrors.company_name}</span>}
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="business_type">
              Business Type
            </label>
            <select
              id="business_type"
              className="form-select"
              value={form.business_type}
              onChange={(event) => updateField("business_type", event.target.value)}
              disabled={isSaving}
            >
              <option value="individual">Individual</option>
              <option value="corporate">Corporate</option>
              <option value="partnership">Partnership</option>
              <option value="sole_proprietor">Sole Proprietor</option>
            </select>
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="category">
              Supplier Category
              <button
                type="button"
                className="supplier-form-page__add-category-toggle"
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
              <option value="">Uncategorized</option>
              {categories.map((option) => (
                <option key={option.id} value={option.id}>
                  {option.name}
                </option>
              ))}
            </select>
            {isAddingCategory && (
              <div className="supplier-form-page__add-category">
                <input
                  className="form-input"
                  placeholder="Category name (e.g. Factory Direct)"
                  value={newCategoryName}
                  onChange={(event) => setNewCategoryName(event.target.value)}
                  disabled={isSavingCategory}
                />
                <input
                  className="form-input"
                  placeholder="Short code (e.g. FACTORY)"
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
            <label className="form-field__label" htmlFor="contact_person">
              Contact Person
            </label>
            <input
              id="contact_person"
              className="form-input"
              value={form.contact_person}
              onChange={(event) => updateField("contact_person", event.target.value)}
              disabled={isSaving}
            />
          </div>
        </div>

        <h2 className="supplier-form-page__section-title">Contact Information</h2>
        <div className="form-grid">
          <div className={`form-field ${fieldErrors.mobile_primary ? "form-field--invalid" : ""}`}>
            <label className="form-field__label" htmlFor="mobile_primary">
              Primary Mobile *
            </label>
            <input
              id="mobile_primary"
              className="form-input"
              value={form.mobile_primary}
              onChange={(event) => updateField("mobile_primary", event.target.value)}
              disabled={isSaving}
              placeholder="03001234567"
            />
            {fieldErrors.mobile_primary && (
              <span className="form-field__error">{fieldErrors.mobile_primary}</span>
            )}
          </div>

          <div className={`form-field ${fieldErrors.mobile_whatsapp ? "form-field--invalid" : ""}`}>
            <label className="form-field__label" htmlFor="mobile_whatsapp">
              WhatsApp Number
            </label>
            <input
              id="mobile_whatsapp"
              className="form-input"
              value={form.mobile_whatsapp}
              onChange={(event) => updateField("mobile_whatsapp", event.target.value)}
              disabled={isSaving}
              placeholder="For digital weighbridge slips"
            />
            {fieldErrors.mobile_whatsapp && (
              <span className="form-field__error">{fieldErrors.mobile_whatsapp}</span>
            )}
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
        </div>

        <h2 className="supplier-form-page__section-title">Address</h2>
        <div className="form-grid">
          <div className="form-field">
            <label className="form-field__label" htmlFor="country">
              Country
            </label>
            <input
              id="country"
              className="form-input"
              value={form.country}
              onChange={(event) => updateField("country", event.target.value)}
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
            <label className="form-field__label" htmlFor="full_address">
              Full Address
            </label>
            <textarea
              id="full_address"
              className="form-textarea"
              value={form.full_address}
              onChange={(event) => updateField("full_address", event.target.value)}
              disabled={isSaving}
            />
          </div>

          <div className="form-field form-field--span-2">
            <label className="form-field__label" htmlFor="pickup_location">
              Pickup Location
            </label>
            <input
              id="pickup_location"
              className="form-input"
              value={form.pickup_location}
              onChange={(event) => updateField("pickup_location", event.target.value)}
              disabled={isSaving}
              placeholder="Where we collect scrap from this supplier"
            />
          </div>
        </div>

        <h2 className="supplier-form-page__section-title">Tax &amp; Compliance</h2>
        <div className="form-grid">
          <div className="form-field">
            <label className="form-field__label" htmlFor="ntn_number">
              NTN Number
            </label>
            <input
              id="ntn_number"
              className="form-input"
              value={form.ntn_number}
              onChange={(event) => updateField("ntn_number", event.target.value)}
              disabled={isSaving}
            />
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
            <label className="form-field__label" htmlFor="license_number">
              License Number
            </label>
            <input
              id="license_number"
              className="form-input"
              value={form.license_number}
              onChange={(event) => updateField("license_number", event.target.value)}
              disabled={isSaving}
              placeholder="Scrap dealing / environmental license"
            />
          </div>
        </div>

        <h2 className="supplier-form-page__section-title">Materials &amp; Operations</h2>
        <div className="form-grid">
          <div className="form-field">
            <label className="form-field__label" htmlFor="preferred_material_grade">
              Preferred Material Grade
            </label>
            <input
              id="preferred_material_grade"
              className="form-input"
              value={form.preferred_material_grade}
              onChange={(event) => updateField("preferred_material_grade", event.target.value)}
              disabled={isSaving}
              placeholder="e.g. HMS1, HMS2, Copper A"
            />
          </div>

          <div className={`form-field ${fieldErrors.rating ? "form-field--invalid" : ""}`}>
            <label className="form-field__label" htmlFor="rating">
              Rating (0–5)
            </label>
            <input
              id="rating"
              type="number"
              min="0"
              max="5"
              step="0.1"
              className="form-input"
              value={form.rating}
              onChange={(event) => updateField("rating", event.target.value)}
              disabled={isSaving}
            />
            {fieldErrors.rating && <span className="form-field__error">{fieldErrors.rating}</span>}
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="contract_type">
              Contract Type
            </label>
            <select
              id="contract_type"
              className="form-select"
              value={form.contract_type}
              onChange={(event) => updateField("contract_type", event.target.value)}
              disabled={isSaving}
            >
              <option value="spot_buy">Spot Buy</option>
              <option value="monthly_contract">Monthly Contract</option>
              <option value="yearly_agreement">Yearly Agreement</option>
            </select>
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="transport_charge_policy">
              Transport Charges
            </label>
            <select
              id="transport_charge_policy"
              className="form-select"
              value={form.transport_charge_policy}
              onChange={(event) => updateField("transport_charge_policy", event.target.value)}
              disabled={isSaving}
            >
              <option value="supplier_pays">Supplier Pays</option>
              <option value="buyer_pays">Buyer Pays</option>
              <option value="shared">Shared</option>
            </select>
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="default_transporter">
              Default Transporter
            </label>
            <input
              id="default_transporter"
              className="form-input"
              value={form.default_transporter}
              onChange={(event) => updateField("default_transporter", event.target.value)}
              disabled={isSaving}
            />
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="vehicle_number">
              Vehicle Number
            </label>
            <input
              id="vehicle_number"
              className="form-input"
              value={form.vehicle_number}
              onChange={(event) => updateField("vehicle_number", event.target.value)}
              disabled={isSaving}
            />
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="weighbridge_preference">
              Weighbridge Preference
            </label>
            <select
              id="weighbridge_preference"
              className="form-select"
              value={form.weighbridge_preference}
              onChange={(event) => updateField("weighbridge_preference", event.target.value)}
              disabled={isSaving}
            >
              <option value="our_weighbridge">Our Weighbridge</option>
              <option value="supplier_slip">Supplier Slip</option>
              <option value="third_party">Third Party</option>
            </select>
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="avg_moisture_deduction">
              Avg. Moisture Deduction (%)
            </label>
            <input
              id="avg_moisture_deduction"
              type="number"
              min="0"
              max="100"
              step="0.01"
              className="form-input"
              value={form.avg_moisture_deduction}
              onChange={(event) => updateField("avg_moisture_deduction", event.target.value)}
              disabled={isSaving}
            />
          </div>

          <div className="form-field form-field--span-2">
            <label className="form-field__label" htmlFor="quality_notes">
              Quality Notes
            </label>
            <textarea
              id="quality_notes"
              className="form-textarea"
              value={form.quality_notes}
              onChange={(event) => updateField("quality_notes", event.target.value)}
              disabled={isSaving}
              placeholder="Internal notes on typical quality"
            />
          </div>
        </div>

        {canEditFinancials ? (
          <>
            <h2 className="supplier-form-page__section-title">
              Financial Information
              <span className="supplier-form-page__section-badge">Restricted</span>
            </h2>
            <div className="form-grid">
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
                <span className="form-field__hint">Balance brought forward from legacy records.</span>
              </div>

              <div className="form-field">
                <label className="form-field__label" htmlFor="payment_terms_days">
                  Payment Terms (Days)
                </label>
                <input
                  id="payment_terms_days"
                  type="number"
                  min="0"
                  className="form-input"
                  value={form.payment_terms_days}
                  onChange={(event) => updateField("payment_terms_days", event.target.value)}
                  disabled={isSaving}
                  placeholder="0 = immediate, 30 = Net-30"
                />
              </div>

              <div className="form-field">
                <label className="form-field__label" htmlFor="preferred_payment_method">
                  Preferred Payment Method
                </label>
                <select
                  id="preferred_payment_method"
                  className="form-select"
                  value={form.preferred_payment_method}
                  onChange={(event) => updateField("preferred_payment_method", event.target.value)}
                  disabled={isSaving}
                >
                  <option value="cash">Cash</option>
                  <option value="bank_transfer">Bank Transfer</option>
                  <option value="check">Check</option>
                  <option value="online">Online Payment</option>
                </select>
              </div>

              <div className="form-field">
                <label className="form-field__label" htmlFor="bank_name">
                  Bank Name
                </label>
                <input
                  id="bank_name"
                  className="form-input"
                  value={form.bank_name}
                  onChange={(event) => updateField("bank_name", event.target.value)}
                  disabled={isSaving}
                />
              </div>

              <div className="form-field">
                <label className="form-field__label" htmlFor="bank_account_no">
                  Bank Account No.
                </label>
                <input
                  id="bank_account_no"
                  className="form-input"
                  value={form.bank_account_no}
                  onChange={(event) => updateField("bank_account_no", event.target.value)}
                  disabled={isSaving}
                />
              </div>

              <div className="form-field">
                <label className="form-field__label" htmlFor="iban">
                  IBAN
                </label>
                <input
                  id="iban"
                  className="form-input"
                  value={form.iban}
                  onChange={(event) => updateField("iban", event.target.value)}
                  disabled={isSaving}
                />
              </div>

              <div className="form-field">
                <label className="form-field__label" htmlFor="preferred_currency">
                  Preferred Currency
                </label>
                <input
                  id="preferred_currency"
                  className="form-input"
                  value={form.preferred_currency}
                  onChange={(event) => updateField("preferred_currency", event.target.value.toUpperCase())}
                  disabled={isSaving}
                  maxLength={3}
                />
              </div>

              <div className="form-field">
                <label className="form-field__label" htmlFor="tax_rate">
                  Tax Rate (%)
                </label>
                <input
                  id="tax_rate"
                  type="number"
                  min="0"
                  step="0.01"
                  className="form-input"
                  value={form.tax_rate}
                  onChange={(event) => updateField("tax_rate", event.target.value)}
                  disabled={isSaving}
                />
              </div>

              <div className="form-field">
                <label className="form-field__label" htmlFor="is_tax_deductible">
                  Withholding Tax
                </label>
                <select
                  id="is_tax_deductible"
                  className="form-select"
                  value={form.is_tax_deductible ? "yes" : "no"}
                  onChange={(event) => updateField("is_tax_deductible", event.target.value === "yes")}
                  disabled={isSaving}
                >
                  <option value="yes">Auto-calculate on payments</option>
                  <option value="no">Not applicable</option>
                </select>
              </div>
            </div>
          </>
        ) : (
          <p className="supplier-form-page__financials-hidden">
            Financial fields (credit limit, opening balance, bank details) are hidden — your role doesn't
            include the <code>supplier.modify_financials</code> permission. They'll be left unchanged.
          </p>
        )}

        <h2 className="supplier-form-page__section-title">Additional Information</h2>
        <div className="form-grid">
          <div className="form-field">
            <label className="form-field__label" htmlFor="status">
              Status
            </label>
            <select
              id="status"
              className="form-select"
              value={form.status}
              onChange={(event) => updateField("status", event.target.value)}
              disabled={isSaving}
            >
              <option value="active">Active</option>
              <option value="inactive">Inactive</option>
            </select>
            <span className="form-field__hint">
              To block a supplier, use the Block action from the supplier's list or detail page instead.
            </span>
          </div>

          <div className="form-field form-field--span-2">
            <label className="form-field__label" htmlFor="internal_notes">
              Internal Notes
            </label>
            <textarea
              id="internal_notes"
              className="form-textarea"
              value={form.internal_notes}
              onChange={(event) => updateField("internal_notes", event.target.value)}
              disabled={isSaving}
              placeholder="Visible only to staff"
            />
          </div>

          <div className="form-field form-field--span-2">
            <label className="form-field__label" htmlFor="remarks">
              Remarks
            </label>
            <textarea
              id="remarks"
              className="form-textarea"
              value={form.remarks}
              onChange={(event) => updateField("remarks", event.target.value)}
              disabled={isSaving}
            />
          </div>
        </div>

        <div className="supplier-form-page__actions">
          <button
            type="button"
            className="btn btn--secondary"
            onClick={() => navigate(-1)}
            disabled={isSaving}
          >
            Cancel
          </button>
          <button type="submit" className="btn btn--primary btn--form-submit" disabled={isSaving}>
            {isSaving ? "Saving..." : isEditMode ? "Save Changes" : "Add Supplier"}
          </button>
        </div>
      </form>
    </div>
  );
}
