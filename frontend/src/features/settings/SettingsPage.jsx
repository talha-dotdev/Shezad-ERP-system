import { useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  getOrganization,
  listSettings,
  updateOrganization,
  updateOrganizationLogo,
  updateSettings,
} from "../../api/settingsService.js";
import { getApiErrorMessage, getApiFieldErrors } from "../../utils/apiError.js";
import { useToast } from "../../context/ToastContext.jsx";
import { useAuth } from "../../context/AuthContext.jsx";
import { useTheme, ACCENT_OPTIONS } from "../../context/ThemeContext.jsx";
import { refreshCompanyBranding } from "../../hooks/useCompanyBranding.js";
import UserAccessManagement from "./UserAccessManagement.jsx";
import BackupRecoverySection from "./BackupRecoverySection.jsx";
import "./SettingsPage.css";

/**
 * Settings module (Phase 1-5).
 *
 * Two data sources merged into one page, matching apps.core's hybrid
 * architecture (see the Settings inspection report):
 *   - Company Profile tab: apps.core.models.Organization, structured
 *     fields (name/business_type/currency/timezone/address/phone/email/
 *     logo) via settingsService.getOrganization/updateOrganization.
 *   - Every other tab: apps.core.settings_registry-backed SystemSetting
 *     values via settingsService.listSettings/updateSettings, grouped by
 *     each item's `category` so this file never has to hardcode what a
 *     key means — the backend's registry is the single source of truth
 *     for label/help_text/type/choices.
 *
 * Reachable only via a route already wrapped in RequirePermission
 * (code="security.owner_settings") and StepUpGuard (scope="settings")
 * in App.jsx — this component doesn't re-check permissions itself,
 * exactly like every other gated feature page in this app.
 */

const CURRENCY_OPTIONS = ["PKR", "USD", "AED", "SAR", "GBP", "EUR"];

// A short, curated list rather than the full IANA tz database — this is a
// single-country business (module brief) with Asia/Karachi as the
// existing default (config/settings.py); a few likely alternates are
// included for anyone running the org from elsewhere.
const TIMEZONE_OPTIONS = [
  "Asia/Karachi",
  "Asia/Dubai",
  "Asia/Riyadh",
  "Asia/Kolkata",
  "UTC",
];

const TABS = [
  { key: "company", label: "Company Profile" },
  { key: "financial", label: "Financial" },
  { key: "sales", label: "Sales" },
  { key: "purchases", label: "Purchases" },
  { key: "khata", label: "Khata" },
  { key: "inventory", label: "Inventory" },
  { key: "employees", label: "Employees" },
  { key: "documents", label: "Printing & Documents" },
  { key: "reports", label: "Reports" },
  { key: "regional", label: "Language & Regional" },
  { key: "appearance", label: "Appearance" },
  { key: "backup", label: "Backup & Recovery" },
  // SRS Section 13/14 — "User & Access Management" is deliberately last
  // and only shown to people who hold user.manage (checked below, not
  // just hidden here — see the docstring at the top of this file: the
  // /settings route itself already requires security.owner_settings,
  // but this extra check keeps the tab list correct if that route-level
  // gate is ever relaxed for other admin roles in the future).
  { key: "access", label: "User & Access Management" },
];

export default function SettingsPage() {
  const { showToast } = useToast();
  const { hasPermission } = useAuth();
  const [searchParams] = useSearchParams();

  const canManageUsers = hasPermission ? hasPermission("user.manage") : true;
  const visibleTabs = useMemo(
    () => TABS.filter((tab) => tab.key !== "access" || canManageUsers),
    [canManageUsers]
  );

  const [activeTab, setActiveTab] = useState(() =>
    searchParams.get("tab") === "access" ? "access" : "company"
  );

  useEffect(() => {
    if (activeTab === "access" && !canManageUsers) setActiveTab("company");
  }, [activeTab, canManageUsers]);

  const [organization, setOrganization] = useState(null);
  const [settingsItems, setSettingsItems] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState("");

  const load = useCallback(async () => {
    setIsLoading(true);
    setLoadError("");
    try {
      const [org, items] = await Promise.all([getOrganization(), listSettings()]);
      setOrganization(org || null);
      setSettingsItems(items || []);
    } catch (error) {
      setLoadError(getApiErrorMessage(error, "Couldn't load Settings."));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const itemsByCategory = useMemo(() => {
    const grouped = {};
    for (const item of settingsItems) {
      const category = item.category || "other";
      grouped[category] = grouped[category] || [];
      grouped[category].push(item);
    }
    return grouped;
  }, [settingsItems]);

  function handleOrganizationSaved(updatedOrg) {
    setOrganization(updatedOrg);
  }

  function handleSettingsSaved(updatedValues) {
    setSettingsItems((current) =>
      current.map((item) =>
        Object.prototype.hasOwnProperty.call(updatedValues, item.key)
          ? { ...item, value: updatedValues[item.key] }
          : item
      )
    );
  }

  if (isLoading) {
    return (
      <div className="settings-page settings-page--loading">
        <p>Loading Settings…</p>
      </div>
    );
  }

  if (loadError) {
    return (
      <div className="settings-page">
        <p className="settings-page__error">{loadError}</p>
        <button type="button" className="btn btn--secondary" onClick={load}>
          Try again
        </button>
      </div>
    );
  }

  return (
    <div className="settings-page">
      <div className="settings-page__header">
        <h1 className="settings-page__title">Settings</h1>
        <p className="settings-page__subtitle">
          Company profile, document branding, and module defaults for the whole organization.
        </p>
      </div>

      <nav className="settings-tabs" aria-label="Settings sections">
        {visibleTabs.map((tab) => (
          <button
            key={tab.key}
            type="button"
            className={`settings-tabs__link${activeTab === tab.key ? " settings-tabs__link--active" : ""}`}
            onClick={() => setActiveTab(tab.key)}
          >
            {tab.label}
          </button>
        ))}
      </nav>

      <div className="settings-page__body">
        {activeTab === "company" && (
          <CompanyProfileSection
            organization={organization}
            onSaved={handleOrganizationSaved}
            showToast={showToast}
          />
        )}

        {activeTab === "financial" && (
          <SettingsCategoryForm
            title="Financial Settings"
            description="Default payment methods used to pre-select a value on new payments. Existing payment records are never changed."
            items={itemsByCategory.financial || []}
            onSaved={handleSettingsSaved}
            showToast={showToast}
          />
        )}

        {activeTab === "sales" && (
          <SettingsCategoryForm
            title="Sales Settings"
            description="Numbering prefixes used for new Sales documents. Existing document numbers are never changed — only records generated after a prefix change use the new value."
            items={itemsByCategory.sales || []}
            onSaved={handleSettingsSaved}
            showToast={showToast}
          />
        )}

        {activeTab === "purchases" && (
          <SettingsCategoryForm
            title="Purchase Settings"
            description="Numbering prefixes used for new Purchase documents. Existing document numbers are never changed."
            items={itemsByCategory.purchases || []}
            onSaved={handleSettingsSaved}
            showToast={showToast}
          />
        )}

        {activeTab === "khata" && (
          <SettingsCategoryForm
            title="Khata Settings"
            description="Numbering prefixes used for new Khata payments, adjustments, and loans. Existing document numbers are never changed."
            items={itemsByCategory.khata || []}
            onSaved={handleSettingsSaved}
            showToast={showToast}
          />
        )}

        {activeTab === "inventory" && (
          <SettingsCategoryForm
            title="Inventory Settings"
            description="Applies only when adding a brand new item and no reorder level is manually entered. Existing items' reorder levels are never changed."
            items={itemsByCategory.inventory || []}
            onSaved={handleSettingsSaved}
            showToast={showToast}
          />
        )}

        {activeTab === "employees" && (
          <SettingsCategoryForm
            title="Employee Settings"
            description="Applies only when adding a brand new employee. Existing employees' payment frequencies are never changed."
            items={itemsByCategory.employees || []}
            onSaved={handleSettingsSaved}
            showToast={showToast}
          />
        )}

        {activeTab === "documents" && (
          <SettingsCategoryForm
            title="Printing & Document Settings"
            description="Shown at the bottom of every PDF/Excel report export, and on printed receipts and statements, in place of the built-in default."
            items={itemsByCategory.documents || []}
            onSaved={handleSettingsSaved}
            showToast={showToast}
          />
        )}

        {activeTab === "reports" && <ReportsSection />}

        {activeTab === "regional" && <RegionalSection />}

        {activeTab === "appearance" && <AppearanceSection />}

        {activeTab === "backup" && <BackupRecoverySection />}

        {activeTab === "access" && canManageUsers && <UserAccessManagement />}
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Appearance — local preference only, no backend call                */
/* ------------------------------------------------------------------ */

const MODE_OPTIONS = [
  { value: "light", label: "Light" },
  { value: "dark", label: "Dark" },
  { value: "system", label: "System" },
];

const DENSITY_OPTIONS = [
  { value: "comfortable", label: "Comfortable", detail: "More breathing room around cards and table rows." },
  { value: "compact", label: "Compact", detail: "Tighter spacing to fit more on screen at once." },
];

/**
 * Purely client-side preferences — theme mode, accent color, density —
 * read/written through ThemeContext (localStorage), with no organization
 * or SystemSetting API call involved. Unlike every other tab on this
 * page there's nothing to "save": each control applies immediately, the
 * same way the existing header ThemeToggle already works, just with more
 * choices surfaced here. Accent is restricted to ACCENT_OPTIONS — a
 * fixed set of presets, never free-form color/CSS input, per the module
 * brief's "no arbitrary user-entered CSS" rule. The product default
 * (Deep Navy body + Emerald accent) stays the out-of-the-box choice for
 * every new browser/session until someone changes it here.
 */
function AppearanceSection() {
  const { mode, setMode, accent, setAccent, density, setDensity } = useTheme();

  return (
    <div className="settings-card">
      <h2 className="settings-card__title">Appearance</h2>
      <p className="settings-card__description">
        These preferences are saved on this device/browser only — they don&rsquo;t change what
        other people in your organization see. The default is always Deep Navy with an Emerald
        accent.
      </p>

      <div className="appearance-section">
        <div className="appearance-section__group">
          <p className="appearance-section__group-label">Theme</p>
          <div className="appearance-section__mode-row" role="radiogroup" aria-label="Theme mode">
            {MODE_OPTIONS.map((option) => (
              <button
                key={option.value}
                type="button"
                role="radio"
                aria-checked={mode === option.value}
                className={`appearance-section__mode-btn${mode === option.value ? " appearance-section__mode-btn--active" : ""}`}
                onClick={() => setMode(option.value)}
              >
                {option.label}
              </button>
            ))}
          </div>
        </div>

        <div className="appearance-section__group">
          <p className="appearance-section__group-label">Accent color</p>
          <div className="appearance-section__swatch-row" role="radiogroup" aria-label="Accent color">
            {ACCENT_OPTIONS.map((option) => (
              <button
                key={option.value}
                type="button"
                role="radio"
                aria-checked={accent === option.value}
                aria-label={option.label}
                title={option.label}
                className={`appearance-section__swatch${accent === option.value ? " appearance-section__swatch--active" : ""}`}
                style={{ "--swatch-color": option.swatch }}
                onClick={() => setAccent(option.value)}
              >
                <span className="appearance-section__swatch-dot" />
              </button>
            ))}
          </div>
        </div>

        <div className="appearance-section__group">
          <p className="appearance-section__group-label">Density</p>
          <div className="appearance-section__density-row" role="radiogroup" aria-label="Layout density">
            {DENSITY_OPTIONS.map((option) => (
              <button
                key={option.value}
                type="button"
                role="radio"
                aria-checked={density === option.value}
                className={`appearance-section__density-btn${density === option.value ? " appearance-section__density-btn--active" : ""}`}
                onClick={() => setDensity(option.value)}
              >
                <span className="appearance-section__density-btn-title">{option.label}</span>
                <span className="appearance-section__density-btn-detail">{option.detail}</span>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Company Profile                                                     */
/* ------------------------------------------------------------------ */

const EMPTY_COMPANY_FORM = {
  name: "",
  business_type: "",
  default_currency: "PKR",
  timezone: "Asia/Karachi",
  address: "",
  phone: "",
  email: "",
  is_active: true,
};

function CompanyProfileSection({ organization, onSaved, showToast }) {
  const [form, setForm] = useState(EMPTY_COMPANY_FORM);
  const [isDirty, setIsDirty] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [isSaving, setIsSaving] = useState(false);

  const [logoFile, setLogoFile] = useState(null);
  const [logoPreview, setLogoPreview] = useState(null);
  const [logoError, setLogoError] = useState("");
  const [isUploadingLogo, setIsUploadingLogo] = useState(false);

  useEffect(() => {
    if (!organization) return;
    setForm({
      name: organization.name || "",
      business_type: organization.business_type || "",
      default_currency: organization.default_currency || "PKR",
      timezone: organization.timezone || "Asia/Karachi",
      address: organization.address || "",
      phone: organization.phone || "",
      email: organization.email || "",
      is_active: organization.is_active ?? true,
    });
    setIsDirty(false);
  }, [organization]);

  function updateField(field, value) {
    setForm((current) => ({ ...current, [field]: value }));
    setIsDirty(true);
    setFieldErrors((current) => {
      if (!current[field]) return current;
      const next = { ...current };
      delete next[field];
      return next;
    });
  }

  function validate() {
    const errors = {};
    if (!form.name.trim()) errors.name = "Company name is required.";
    if (form.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) {
      errors.email = "Enter a valid email address.";
    }
    return errors;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setFormError("");
    const errors = validate();
    if (Object.keys(errors).length) {
      setFieldErrors(errors);
      return;
    }
    setIsSaving(true);
    try {
      const updated = await updateOrganization(organization.id, form);
      onSaved(updated);
      setIsDirty(false);
      showToast("Company profile updated.");
      refreshCompanyBranding();
    } catch (error) {
      setFormError(getApiErrorMessage(error, "Couldn't save the company profile."));
      setFieldErrors(getApiFieldErrors(error) || {});
    } finally {
      setIsSaving(false);
    }
  }

  function handleLogoChange(event) {
    const file = event.target.files?.[0];
    setLogoError("");
    if (!file) return;
    if (!file.type.startsWith("image/")) {
      setLogoError("Please choose an image file (PNG, JPG, etc.).");
      return;
    }
    if (file.size > 2 * 1024 * 1024) {
      setLogoError("Logo must be smaller than 2 MB.");
      return;
    }
    setLogoFile(file);
    setLogoPreview(URL.createObjectURL(file));
  }

  async function handleLogoUpload() {
    if (!logoFile || !organization) return;
    setIsUploadingLogo(true);
    setLogoError("");
    try {
      const updated = await updateOrganizationLogo(organization.id, logoFile);
      onSaved(updated);
      setLogoFile(null);
      setLogoPreview(null);
      showToast("Company logo updated.");
      refreshCompanyBranding();
    } catch (error) {
      setLogoError(getApiErrorMessage(error, "Couldn't upload the logo."));
    } finally {
      setIsUploadingLogo(false);
    }
  }

  if (!organization) {
    return <p className="settings-page__error">No organization found for this account.</p>;
  }

  return (
    <div className="settings-card">
      <h2 className="settings-card__title">Company Profile</h2>
      <p className="settings-card__description">
        Shown on Reports/PDF/Excel letterheads and printed receipts &amp; statements wherever a company
        header is rendered.
      </p>

      {formError && <p className="settings-page__error">{formError}</p>}

      <div className="settings-logo-row">
        <div className="settings-logo-preview">
          {logoPreview || organization.logo_url ? (
            <img src={logoPreview || organization.logo_url} alt="Company logo" />
          ) : (
            <span className="settings-logo-preview__placeholder">No logo</span>
          )}
        </div>
        <div className="settings-logo-controls">
          <label className="btn btn--secondary" htmlFor="company-logo-input">
            Choose logo
          </label>
          <input
            id="company-logo-input"
            type="file"
            accept="image/*"
            className="settings-logo-input"
            onChange={handleLogoChange}
          />
          {logoFile && (
            <button
              type="button"
              className="btn btn--primary"
              onClick={handleLogoUpload}
              disabled={isUploadingLogo}
            >
              {isUploadingLogo ? "Uploading…" : "Upload logo"}
            </button>
          )}
          {logoError && <span className="form-field__error">{logoError}</span>}
        </div>
      </div>

      <form onSubmit={handleSubmit} className="settings-form">
        <div className="settings-form__grid">
          <div className={`form-field ${fieldErrors.name ? "form-field--invalid" : ""}`}>
            <label className="form-field__label" htmlFor="company-name">Company name</label>
            <input
              id="company-name"
              type="text"
              className="form-input"
              value={form.name}
              onChange={(event) => updateField("name", event.target.value)}
            />
            {fieldErrors.name && <span className="form-field__error">{fieldErrors.name}</span>}
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="company-business-type">Business type</label>
            <input
              id="company-business-type"
              type="text"
              className="form-input"
              value={form.business_type}
              onChange={(event) => updateField("business_type", event.target.value)}
            />
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="company-currency">Default currency</label>
            <select
              id="company-currency"
              className="form-select"
              value={form.default_currency}
              onChange={(event) => updateField("default_currency", event.target.value)}
            >
              {CURRENCY_OPTIONS.map((code) => (
                <option key={code} value={code}>{code}</option>
              ))}
            </select>
          </div>

          <div className="form-field">
            <label className="form-field__label" htmlFor="company-timezone">Timezone</label>
            <select
              id="company-timezone"
              className="form-select"
              value={form.timezone}
              onChange={(event) => updateField("timezone", event.target.value)}
            >
              {TIMEZONE_OPTIONS.map((tz) => (
                <option key={tz} value={tz}>{tz}</option>
              ))}
            </select>
          </div>

          <div className={`form-field ${fieldErrors.phone ? "form-field--invalid" : ""}`}>
            <label className="form-field__label" htmlFor="company-phone">Phone</label>
            <input
              id="company-phone"
              type="text"
              className="form-input"
              value={form.phone}
              onChange={(event) => updateField("phone", event.target.value)}
            />
            {fieldErrors.phone && <span className="form-field__error">{fieldErrors.phone}</span>}
          </div>

          <div className={`form-field ${fieldErrors.email ? "form-field--invalid" : ""}`}>
            <label className="form-field__label" htmlFor="company-email">Email</label>
            <input
              id="company-email"
              type="email"
              className="form-input"
              value={form.email}
              onChange={(event) => updateField("email", event.target.value)}
            />
            {fieldErrors.email && <span className="form-field__error">{fieldErrors.email}</span>}
          </div>

          <div className="form-field settings-form__grid-full">
            <label className="form-field__label" htmlFor="company-address">Address</label>
            <textarea
              id="company-address"
              rows={2}
              className="form-textarea"
              value={form.address}
              onChange={(event) => updateField("address", event.target.value)}
            />
          </div>

          <label className="settings-checkbox">
            <input
              type="checkbox"
              checked={form.is_active}
              onChange={(event) => updateField("is_active", event.target.checked)}
            />
            Organization active
          </label>
        </div>

        <div className="settings-form__actions">
          {isDirty && <span className="settings-form__unsaved">Unsaved changes</span>}
          <button type="submit" className="btn btn--primary" disabled={isSaving || !isDirty}>
            {isSaving ? "Saving…" : "Save changes"}
          </button>
        </div>
      </form>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Generic module-settings form (Sales/Purchases/Khata/Inventory/etc.) */
/* ------------------------------------------------------------------ */

function SettingsCategoryForm({ title, description, items, onSaved, showToast }) {
  const [values, setValues] = useState({});
  const [dirtyKeys, setDirtyKeys] = useState(new Set());
  const [isSaving, setIsSaving] = useState(false);
  const [formError, setFormError] = useState("");

  useEffect(() => {
    const initial = {};
    for (const item of items) initial[item.key] = item.value ?? "";
    setValues(initial);
    setDirtyKeys(new Set());
  }, [items]);

  function updateValue(key, value) {
    setValues((current) => ({ ...current, [key]: value }));
    setDirtyKeys((current) => new Set(current).add(key));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setFormError("");
    if (dirtyKeys.size === 0) return;

    const updates = {};
    for (const key of dirtyKeys) {
      updates[key] = values[key] === "" ? null : values[key];
    }

    setIsSaving(true);
    try {
      const updated = await updateSettings(updates);
      onSaved(updated);
      setDirtyKeys(new Set());
      showToast(`${title} saved.`);
    } catch (error) {
      setFormError(getApiErrorMessage(error, "Couldn't save these settings."));
    } finally {
      setIsSaving(false);
    }
  }

  if (items.length === 0) {
    return (
      <div className="settings-card">
        <h2 className="settings-card__title">{title}</h2>
        <p className="settings-card__description">No configurable settings in this category yet.</p>
      </div>
    );
  }

  return (
    <div className="settings-card">
      <h2 className="settings-card__title">{title}</h2>
      {description && <p className="settings-card__description">{description}</p>}

      {formError && <p className="settings-page__error">{formError}</p>}

      <form onSubmit={handleSubmit} className="settings-form">
        <div className="settings-form__grid">
          {items.map((item) => (
            <div key={item.key} className="form-field">
              <label className="form-field__label" htmlFor={`setting-${item.key}`}>{item.label}</label>
              {item.type === "choice" ? (
                <select
                  id={`setting-${item.key}`}
                  className="form-select"
                  value={values[item.key] ?? ""}
                  onChange={(event) => updateValue(item.key, event.target.value)}
                >
                  {(item.choices || []).map((choice) => (
                    <option key={choice} value={choice}>
                      {choice.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase())}
                    </option>
                  ))}
                </select>
              ) : item.type === "decimal" ? (
                <input
                  id={`setting-${item.key}`}
                  type="number"
                  step="0.01"
                  min="0"
                  className="form-input"
                  value={values[item.key] ?? ""}
                  onChange={(event) => updateValue(item.key, event.target.value)}
                />
              ) : (
                <input
                  id={`setting-${item.key}`}
                  type="text"
                  className="form-input"
                  value={values[item.key] ?? ""}
                  onChange={(event) => updateValue(item.key, event.target.value)}
                />
              )}
              {item.help_text && <p className="form-field__hint">{item.help_text}</p>}
            </div>
          ))}
        </div>

        <div className="settings-form__actions">
          {dirtyKeys.size > 0 && <span className="settings-form__unsaved">Unsaved changes</span>}
          <button
            type="submit"
            className="btn btn--primary"
            disabled={isSaving || dirtyKeys.size === 0}
          >
            {isSaving ? "Saving…" : "Save changes"}
          </button>
        </div>
      </form>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Reports (info-only — Reports module itself stays untouched)         */
/* ------------------------------------------------------------------ */

function ReportsSection() {
  return (
    <div className="settings-card">
      <h2 className="settings-card__title">Reports</h2>
      <p className="settings-card__description">
        Report calculations and layouts are not configurable here to keep every generated report
        consistent and auditable. The company letterhead (name/address/phone/email/logo) and the
        document footer text used on every Report export are controlled from the{" "}
        <strong>Company Profile</strong> and <strong>Printing &amp; Documents</strong> tabs.
      </p>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Language & Regional (architecture placeholder — no i18n yet)        */
/* ------------------------------------------------------------------ */

function RegionalSection() {
  return (
    <div className="settings-card">
      <h2 className="settings-card__title">Language &amp; Regional</h2>
      <p className="settings-card__description">
        This ERP currently runs in English only. This tab is reserved for a future Urdu language
        option — no translations are implemented yet, so the selector below is disabled.
      </p>
      <div className="settings-form__grid">
        <div className="form-field">
          <label className="form-field__label" htmlFor="regional-language">Interface language</label>
          <select id="regional-language" className="form-select" value="en" disabled>
            <option value="en">English</option>
            <option value="ur">Urdu (coming soon)</option>
          </select>
        </div>
      </div>
    </div>
  );
}
