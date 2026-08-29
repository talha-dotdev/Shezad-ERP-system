import axiosClient from "./axiosClient.js";

/**
 * Settings module API calls.
 *
 * Two backend sources, matching apps.core's hybrid architecture:
 *   - "/v1/core/organizations/"   <- structured Company Profile fields
 *     (name/business_type/currency/timezone/address/phone/email/logo),
 *     already a full ModelViewSet (see apps/core/urls.py).
 *   - "/v1/core/settings-summary/" <- resolved SystemSetting values +
 *     display metadata (label/help_text/category/type/choices) for
 *     every registered key in apps.core.settings_registry, so this page
 *     never has to hardcode what a key means or its default.
 *
 * Both require the "security.owner_settings" permission for writes (see
 * apps.core.permissions.IsOwnerSettingsOrReadOnly and
 * apps.core.views.SettingsSummaryView) — a non-Owner never even reaches
 * this page (Sidebar/App.jsx gate it with RequirePermission), but the
 * backend enforces it independently either way.
 */
const ORGANIZATIONS_BASE = "/v1/core/organizations/";
const SETTINGS_SUMMARY_URL = "/v1/core/settings-summary/";
const PUBLIC_BRANDING_URL = "/v1/core/public/branding/";

/* ---------------------------------------------------------------- */
/* Company Profile (Organization)                                    */
/* ---------------------------------------------------------------- */

/** Returns the caller's single Organization row (OrganizationViewSet always scopes to it). */
export async function getOrganization() {
  const response = await axiosClient.get(ORGANIZATIONS_BASE);
  const results = response.data?.results ?? response.data;
  return Array.isArray(results) ? results[0] : results;
}

/**
 * @param {string} id
 * @param {object} payload - plain fields (name/business_type/default_currency/
 *   timezone/address/phone/email/is_active). Omit `logo` here — use
 *   updateOrganizationLogo() for the file itself since it needs multipart.
 */
export async function updateOrganization(id, payload) {
  const response = await axiosClient.patch(`${ORGANIZATIONS_BASE}${id}/`, payload);
  return response.data;
}

/** @param {string} id  @param {File} file */
export async function updateOrganizationLogo(id, file) {
  const formData = new FormData();
  formData.append("logo", file);
  const response = await axiosClient.patch(`${ORGANIZATIONS_BASE}${id}/`, formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return response.data;
}

/**
 * Logo fix: unauthenticated company-branding lookup ({name, logo_url}).
 * The one endpoint the Login page (and anything else that has to render
 * before a session exists) can call instead of the auth-gated
 * OrganizationViewSet above — same underlying Organization row, so
 * there's still exactly one source of truth for the company logo.
 */
export async function getPublicBranding() {
  const response = await axiosClient.get(PUBLIC_BRANDING_URL);
  return response.data;
}

/* ---------------------------------------------------------------- */
/* Resolved module settings (SystemSetting, via settings-summary)    */
/* ---------------------------------------------------------------- */

/**
 * @returns {Promise<Array<{key, value, label, help_text, category, type, choices}>>}
 */
export async function listSettings() {
  const response = await axiosClient.get(SETTINGS_SUMMARY_URL);
  return response.data;
}

/**
 * Bulk-updates one or more registered setting keys.
 * @param {Record<string, unknown>} updates - e.g. { "sales.numbering_prefix": "SALE" }
 */
export async function updateSettings(updates) {
  const response = await axiosClient.patch(SETTINGS_SUMMARY_URL, updates);
  return response.data;
}
