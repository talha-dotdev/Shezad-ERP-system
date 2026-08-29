import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  createDepartment,
  createDesignation,
  createEmployee,
  getEmployee,
  listDepartments,
  listDesignations,
  listEmployees,
  updateEmployee,
} from "../../api/employeesService.js";
import { getApiErrorMessage, getApiFieldErrors } from "../../utils/apiError.js";
import { useToast } from "../../context/ToastContext.jsx";
import { listSettings } from "../../api/settingsService.js";
import useDraftAutosave from "../../hooks/useDraftAutosave.js";
import DraftsPanel from "../../components/drafts/DraftsPanel.jsx";
import "./EmployeeFormPage.css";

const EMPTY_FORM = {
  full_name: "",
  cnic: "",
  mobile: "",
  whatsapp: "",
  email: "",
  address: "",
  city: "",
  joining_date: "",
  department: "",
  designation: "",
  employment_type: "full_time",
  status: "active",
  supervisor: "",
  notes: "",
  payment_frequency: "daily",
  daily_rate: "",
  weekly_rate: "",
  monthly_salary: "",
  custom_payment_amount: "",
  custom_payment_notes: "",
};

/**
 * Client-side checks catch obvious mistakes before a round trip; the
 * server-side validators in apps/employees/serializers.py
 * (EmployeeSerializer) remain the source of truth — their errors are
 * shown per-field via fieldErrors regardless of what this function
 * finds. Mirrors apps/customers/features/CustomerFormPage.jsx's
 * validate().
 */
function validate(form) {
  const errors = {};
  if (!form.full_name.trim()) errors.full_name = "Full name is required.";
  if (!form.mobile.trim()) {
    errors.mobile = "Mobile number is required.";
  } else if (!/^\+?[0-9\-\s]{7,20}$/.test(form.mobile.trim())) {
    errors.mobile = "Enter a valid phone number.";
  }
  if (form.whatsapp && !/^\+?[0-9\-\s]{7,20}$/.test(form.whatsapp.trim())) {
    errors.whatsapp = "Enter a valid phone number.";
  }
  if (form.email && !/^\S+@\S+\.\S+$/.test(form.email)) {
    errors.email = "Enter a valid email address.";
  }
  const rateFieldByFrequency = {
    daily: "daily_rate",
    weekly: "weekly_rate",
    monthly: "monthly_salary",
  };
  const rateField = rateFieldByFrequency[form.payment_frequency];
  if (rateField && !form[rateField]) {
    errors[rateField] = `Required when payment frequency is ${form.payment_frequency}.`;
  }
  return errors;
}

function initials(name = "") {
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() || "")
    .join("");
}

export default function EmployeeFormPage() {
  const { id } = useParams();
  const isEditMode = Boolean(id);
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [form, setForm] = useState(EMPTY_FORM);
  const [employeeCode, setEmployeeCode] = useState("");
  const [photoFile, setPhotoFile] = useState(null);
  const [photoPreview, setPhotoPreview] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [isLoading, setIsLoading] = useState(isEditMode);
  const [isSaving, setIsSaving] = useState(false);

  const [departments, setDepartments] = useState([]);
  const [designations, setDesignations] = useState([]);
  const [supervisorOptions, setSupervisorOptions] = useState([]);

  // Quick "add department/designation" — same inline-creation pattern as
  // apps/suppliers/features/SupplierFormPage.jsx's Supplier Category
  // dropdown (see that file's comment for the rationale): the picker had
  // nowhere to create a new lookup value, so this adds the smallest
  // possible creation UI right next to the dropdown instead of a
  // separate management screen navigation detour mid-form.
  const [addingLookup, setAddingLookup] = useState(null); // "department" | "designation" | null
  const [newLookupName, setNewLookupName] = useState("");
  const [lookupError, setLookupError] = useState("");
  const [isSavingLookup, setIsSavingLookup] = useState(false);

  const refreshDepartments = useCallback(() => {
    return listDepartments({ page_size: 100, is_active: true })
      .then((result) => setDepartments(result.results || []))
      .catch(() => setDepartments([]));
  }, []);

  const refreshDesignations = useCallback(() => {
    return listDesignations({ page_size: 100, is_active: true })
      .then((result) => setDesignations(result.results || []))
      .catch(() => setDesignations([]));
  }, []);

  useEffect(() => {
    refreshDepartments();
    refreshDesignations();
    listEmployees({ page_size: 100, archived: "false" })
      .then((result) => setSupervisorOptions(result.results || []))
      .catch(() => setSupervisorOptions([]));
  }, [refreshDepartments, refreshDesignations]);

  // Settings module (Phase 4): pre-fill payment frequency from the
  // org-wide "employees.default_payment_frequency" setting, but only for
  // a brand NEW employee — never overwrites an employee already being
  // edited, and only if the person hasn't already changed the field
  // themselves. Silently no-ops on any error; "daily" (the existing
  // hardcoded default) remains the fallback either way.
  useEffect(() => {
    if (isEditMode) return;
    let cancelled = false;
    listSettings()
      .then((items) => {
        if (cancelled) return;
        const setting = items.find((item) => item.key === "employees.default_payment_frequency");
        if (!setting?.value) return;
        setForm((current) =>
          current.payment_frequency === EMPTY_FORM.payment_frequency
            ? { ...current, payment_frequency: setting.value }
            : current
        );
      })
      .catch(() => {
        // Non-critical — the employee form works fine with the plain "daily" default.
      });
    return () => {
      cancelled = true;
    };
  }, [isEditMode]);

  async function handleCreateLookup(event) {
    event.preventDefault();
    if (!newLookupName.trim()) {
      setLookupError("Name is required.");
      return;
    }
    setLookupError("");
    setIsSavingLookup(true);
    try {
      if (addingLookup === "department") {
        const created = await createDepartment({ name: newLookupName.trim() });
        await refreshDepartments();
        updateField("department", created.id);
        showToast("Department created.");
      } else {
        const created = await createDesignation({ name: newLookupName.trim() });
        await refreshDesignations();
        updateField("designation", created.id);
        showToast("Designation created.");
      }
      setNewLookupName("");
      setAddingLookup(null);
    } catch (err) {
      setLookupError(getApiErrorMessage(err, "Couldn't create that."));
    } finally {
      setIsSavingLookup(false);
    }
  }

  const loadEmployee = useCallback(async () => {
    setIsLoading(true);
    setFormError("");
    try {
      const employee = await getEmployee(id);
      setEmployeeCode(employee.employee_code || "");
      setPhotoPreview(employee.photo || "");
      const loadedForm = {
        full_name: employee.full_name || "",
        cnic: employee.cnic || "",
        mobile: employee.mobile || "",
        whatsapp: employee.whatsapp || "",
        email: employee.email || "",
        address: employee.address || "",
        city: employee.city || "",
        joining_date: employee.joining_date || "",
        department: employee.department || "",
        designation: employee.designation || "",
        employment_type: employee.employment_type || "full_time",
        status: employee.status || "active",
        supervisor: employee.supervisor || "",
        notes: employee.notes || "",
        payment_frequency: employee.payment_frequency || "daily",
        daily_rate: employee.daily_rate ?? "",
        weekly_rate: employee.weekly_rate ?? "",
        monthly_salary: employee.monthly_salary ?? "",
        custom_payment_amount: employee.custom_payment_amount ?? "",
        custom_payment_notes: employee.custom_payment_notes || "",
      };
      setForm(loadedForm);
      // Pre-handover fix (Problem 4) — see CustomerFormPage.jsx for the
      // identical pattern/reasoning.
      baselineFormRef.current = loadedForm;
    } catch (err) {
      setFormError(getApiErrorMessage(err, "Couldn't load this employee."));
    } finally {
      setIsLoading(false);
    }
  }, [id]);

  useEffect(() => {
    if (isEditMode) loadEmployee();
  }, [isEditMode, loadEmployee]);

  // Pre-handover fix (Problem 4) — draft autosave for both Add/Edit
  // Employee (doc explicitly lists "EMPLOYEES: Add/Edit Employee").
  // Excludes the photo upload entirely — a File object can't be
  // meaningfully JSON-serialized into a draft, and re-selecting a photo
  // isn't the kind of typed-text work this feature is protecting
  // against losing. See CustomerFormPage.jsx for the identical
  // baseline/dirty-check pattern this mirrors.
  const baselineFormRef = useRef(EMPTY_FORM);
  const draftFormType = isEditMode ? "edit_employee" : "new_employee";
  const isDraftDirty = useMemo(
    () => JSON.stringify(form) !== JSON.stringify(baselineFormRef.current),
    [form]
  );
  const draft = useDraftAutosave({
    module: "employees",
    formType: draftFormType,
    recordId: isEditMode ? id : "",
    title: form.full_name || "New employee",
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

  function handlePhotoChange(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    setPhotoFile(file);
    setPhotoPreview(URL.createObjectURL(file));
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
      email: form.email || null,
      joining_date: form.joining_date || null,
      department: form.department || null,
      designation: form.designation || null,
      supervisor: form.supervisor || null,
      photo: photoFile || undefined,
      daily_rate: form.daily_rate || null,
      weekly_rate: form.weekly_rate || null,
      monthly_salary: form.monthly_salary || null,
      custom_payment_amount: form.custom_payment_amount || null,
    };

    try {
      const saved = isEditMode ? await updateEmployee(id, payload) : await createEmployee(payload);
      await draft.discard();
      navigate(`/employees/${saved.id}`);
    } catch (err) {
      setFormError(getApiErrorMessage(err, "Couldn't save this employee."));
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
      <div className="employee-form-page">
        <p className="employee-form-page__loading">Loading employee...</p>
      </div>
    );
  }

  return (
    <div className="employee-form-page">
      <div className="employee-form-page__header">
        <div>
          <p className="employee-form-page__breadcrumb">
            <Link to="/employees">Employees</Link> / {isEditMode ? "Edit" : "New"}
          </p>
          <h1 className="employee-form-page__title">{isEditMode ? "Edit Employee" : "Add Employee"}</h1>
        </div>
        {isEditMode && employeeCode && (
          <span className="employee-form-page__code-badge">{employeeCode}</span>
        )}
      </div>

      <DraftsPanel
        module="employees"
        formType={draftFormType}
        recordId={isEditMode ? id : ""}
        onContinue={handleContinueDraft}
      />

      <form className="employee-form-page__card" onSubmit={handleSubmit} noValidate>
        {formError && <p className="employee-form-page__form-error">{formError}</p>}

        <h2 className="employee-form-page__section-title">Basic Information</h2>
        <div className="form-grid">
          <div className="form-field form-field--span-2">
            <label className="form-field__label">Photo</label>
            <div className="employee-form-page__photo-row">
              {photoPreview ? (
                <img className="employee-form-page__photo-preview" src={photoPreview} alt="" />
              ) : (
                <span className="employee-form-page__photo-fallback">{initials(form.full_name) || "?"}</span>
              )}
              <input type="file" accept="image/*" onChange={handlePhotoChange} disabled={isSaving} />
            </div>
          </div>

          <div className={`form-field ${fieldErrors.full_name ? "form-field--invalid" : ""}`}>
            <label className="form-field__label" htmlFor="full_name">
              Full Name *
            </label>
            <input
              id="full_name"
              className="form-input"
              value={form.full_name}
              onChange={(event) => updateField("full_name", event.target.value)}
              disabled={isSaving}
            />
            {fieldErrors.full_name && <span className="form-field__error">{fieldErrors.full_name}</span>}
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
              placeholder="42101-1234567-1"
            />
          </div>

          <div className={`form-field ${fieldErrors.mobile ? "form-field--invalid" : ""}`}>
            <label className="form-field__label" htmlFor="mobile">
              Mobile *
            </label>
            <input
              id="mobile"
              className="form-input"
              value={form.mobile}
              onChange={(event) => updateField("mobile", event.target.value)}
              disabled={isSaving}
              placeholder="03001234567"
            />
            {fieldErrors.mobile && <span className="form-field__error">{fieldErrors.mobile}</span>}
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

        <h2 className="employee-form-page__section-title">Employment</h2>
        <div className="form-grid">
          <div className="form-field">
            <label className="form-field__label" htmlFor="joining_date">
              Joining Date
            </label>
            <input
              id="joining_date"
              type="date"
              className="form-input"
              value={form.joining_date}
              onChange={(event) => updateField("joining_date", event.target.value)}
              disabled={isSaving}
            />
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="department">
              Department
              <button
                type="button"
                className="employee-form-page__add-lookup-toggle"
                onClick={() => {
                  setAddingLookup(addingLookup === "department" ? null : "department");
                  setLookupError("");
                  setNewLookupName("");
                }}
              >
                {addingLookup === "department" ? "Cancel" : "+ Add new"}
              </button>
            </label>
            <select
              id="department"
              className="form-select"
              value={form.department}
              onChange={(event) => updateField("department", event.target.value)}
              disabled={isSaving}
            >
              <option value="">\u2014 None \u2014</option>
              {departments.map((dept) => (
                <option key={dept.id} value={dept.id}>
                  {dept.name}
                </option>
              ))}
            </select>
            {addingLookup === "department" && (
              <form className="employee-form-page__add-lookup" onSubmit={handleCreateLookup}>
                <input
                  className="form-input"
                  placeholder="New department name"
                  value={newLookupName}
                  onChange={(event) => setNewLookupName(event.target.value)}
                  disabled={isSavingLookup}
                  autoFocus
                />
                <button type="submit" className="btn btn--secondary btn--sm" disabled={isSavingLookup}>
                  {isSavingLookup ? "Saving..." : "Save"}
                </button>
                {lookupError && <span className="form-field__error">{lookupError}</span>}
              </form>
            )}
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="designation">
              Designation
              <button
                type="button"
                className="employee-form-page__add-lookup-toggle"
                onClick={() => {
                  setAddingLookup(addingLookup === "designation" ? null : "designation");
                  setLookupError("");
                  setNewLookupName("");
                }}
              >
                {addingLookup === "designation" ? "Cancel" : "+ Add new"}
              </button>
            </label>
            <select
              id="designation"
              className="form-select"
              value={form.designation}
              onChange={(event) => updateField("designation", event.target.value)}
              disabled={isSaving}
            >
              <option value="">\u2014 None \u2014</option>
              {designations.map((desig) => (
                <option key={desig.id} value={desig.id}>
                  {desig.name}
                </option>
              ))}
            </select>
            {addingLookup === "designation" && (
              <form className="employee-form-page__add-lookup" onSubmit={handleCreateLookup}>
                <input
                  className="form-input"
                  placeholder="New designation name"
                  value={newLookupName}
                  onChange={(event) => setNewLookupName(event.target.value)}
                  disabled={isSavingLookup}
                  autoFocus
                />
                <button type="submit" className="btn btn--secondary btn--sm" disabled={isSavingLookup}>
                  {isSavingLookup ? "Saving..." : "Save"}
                </button>
                {lookupError && <span className="form-field__error">{lookupError}</span>}
              </form>
            )}
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="employment_type">
              Employment Type
            </label>
            <select
              id="employment_type"
              className="form-select"
              value={form.employment_type}
              onChange={(event) => updateField("employment_type", event.target.value)}
              disabled={isSaving}
            >
              <option value="full_time">Full-time</option>
              <option value="part_time">Part-time</option>
              <option value="contract">Contract</option>
            </select>
          </div>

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
          </div>

          <div className={`form-field ${fieldErrors.supervisor ? "form-field--invalid" : ""}`}>
            <label className="form-field__label" htmlFor="supervisor">
              Supervisor / Manager
            </label>
            <select
              id="supervisor"
              className="form-select"
              value={form.supervisor}
              onChange={(event) => updateField("supervisor", event.target.value)}
              disabled={isSaving}
            >
              <option value="">\u2014 None \u2014</option>
              {supervisorOptions
                .filter((employee) => employee.id !== id)
                .map((employee) => (
                  <option key={employee.id} value={employee.id}>
                    {employee.full_name} ({employee.employee_code})
                  </option>
                ))}
            </select>
            {fieldErrors.supervisor && <span className="form-field__error">{fieldErrors.supervisor}</span>}
          </div>
        </div>

        <h2 className="employee-form-page__section-title">Salary / Payment Arrangement</h2>
        <div className="form-grid">
          <div className="form-field">
            <label className="form-field__label" htmlFor="payment_frequency">
              Payment Frequency
            </label>
            <select
              id="payment_frequency"
              className="form-select"
              value={form.payment_frequency}
              onChange={(event) => updateField("payment_frequency", event.target.value)}
              disabled={isSaving}
            >
              <option value="daily">Daily</option>
              <option value="weekly">Weekly</option>
              <option value="monthly">Monthly</option>
              <option value="custom">Custom</option>
            </select>
          </div>

          {form.payment_frequency === "daily" && (
            <div className={`form-field ${fieldErrors.daily_rate ? "form-field--invalid" : ""}`}>
              <label className="form-field__label" htmlFor="daily_rate">
                Daily Rate
              </label>
              <input
                id="daily_rate"
                type="number"
                min="0"
                step="0.01"
                className="form-input"
                value={form.daily_rate}
                onChange={(event) => updateField("daily_rate", event.target.value)}
                disabled={isSaving}
              />
              {fieldErrors.daily_rate && <span className="form-field__error">{fieldErrors.daily_rate}</span>}
            </div>
          )}

          {form.payment_frequency === "weekly" && (
            <div className={`form-field ${fieldErrors.weekly_rate ? "form-field--invalid" : ""}`}>
              <label className="form-field__label" htmlFor="weekly_rate">
                Weekly Rate
              </label>
              <input
                id="weekly_rate"
                type="number"
                min="0"
                step="0.01"
                className="form-input"
                value={form.weekly_rate}
                onChange={(event) => updateField("weekly_rate", event.target.value)}
                disabled={isSaving}
              />
              {fieldErrors.weekly_rate && <span className="form-field__error">{fieldErrors.weekly_rate}</span>}
            </div>
          )}

          {form.payment_frequency === "monthly" && (
            <div className={`form-field ${fieldErrors.monthly_salary ? "form-field--invalid" : ""}`}>
              <label className="form-field__label" htmlFor="monthly_salary">
                Monthly Salary
              </label>
              <input
                id="monthly_salary"
                type="number"
                min="0"
                step="0.01"
                className="form-input"
                value={form.monthly_salary}
                onChange={(event) => updateField("monthly_salary", event.target.value)}
                disabled={isSaving}
              />
              {fieldErrors.monthly_salary && <span className="form-field__error">{fieldErrors.monthly_salary}</span>}
            </div>
          )}

          {form.payment_frequency === "custom" && (
            <>
              <div className="form-field">
                <label className="form-field__label" htmlFor="custom_payment_amount">
                  Custom Amount (optional)
                </label>
                <input
                  id="custom_payment_amount"
                  type="number"
                  min="0"
                  step="0.01"
                  className="form-input"
                  value={form.custom_payment_amount}
                  onChange={(event) => updateField("custom_payment_amount", event.target.value)}
                  disabled={isSaving}
                />
              </div>
              <div className="form-field form-field--span-2">
                <label className="form-field__label" htmlFor="custom_payment_notes">
                  Custom Arrangement Notes
                </label>
                <textarea
                  id="custom_payment_notes"
                  className="form-textarea"
                  placeholder="Describe the agreed pay arrangement..."
                  value={form.custom_payment_notes}
                  onChange={(event) => updateField("custom_payment_notes", event.target.value)}
                  disabled={isSaving}
                />
              </div>
            </>
          )}
        </div>

        <h2 className="employee-form-page__section-title">Additional</h2>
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

        <div className="employee-form-page__actions">
          <button type="button" className="btn btn--secondary" onClick={() => navigate(-1)} disabled={isSaving}>
            Cancel
          </button>
          <button type="submit" className="btn btn--primary btn--form-submit" disabled={isSaving}>
            {isSaving ? "Saving..." : isEditMode ? "Save Changes" : "Add Employee"}
          </button>
        </div>
      </form>
    </div>
  );
}
