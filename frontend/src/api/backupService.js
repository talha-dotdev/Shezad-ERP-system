import axiosClient from "./axiosClient.js";

/**
 * apps.core's Backup & Recovery endpoints (see apps/core/urls.py +
 * apps/core/backup_views.py). Lives under "/v1/core/backups/", alongside
 * every other apps.core resource (organizations, warehouses, settings).
 */
const BASE = "/v1/core/backups/";

/** {enabled, frequency, time, day_of_week, retention_days} */
export async function getBackupSettings() {
  const response = await axiosClient.get(`${BASE}settings/`);
  return response.data;
}

/** @param {{enabled: boolean, frequency: "daily"|"weekly", time: string, day_of_week?: string, retention_days: number}} payload */
export async function updateBackupSettings(payload) {
  const response = await axiosClient.patch(`${BASE}settings/`, payload);
  return response.data;
}

/** {last_backup, last_successful_backup, next_scheduled_at, automatic_backups_enabled} */
export async function getBackupStatus() {
  const response = await axiosClient.get(`${BASE}status/`);
  return response.data;
}

/** Triggers "Backup Now". Returns the new BackupRecord (status "pending") immediately — the
 * actual dump/upload finishes on the server in the background; poll listBackupHistory()/
 * getBackupStatus() to see it flip to successful/failed. */
export async function runBackupNow() {
  const response = await axiosClient.post(`${BASE}run/`);
  return response.data;
}

/** Paginated backup history: { count, next, previous, results }. */
export async function listBackupHistory(params = {}) {
  const response = await axiosClient.get(BASE, { params });
  return response.data;
}

/**
 * Downloads one backup file. The backend returns either:
 *   - JSON { download_url } when object storage is configured — opened in
 *     a new tab as a short-lived signed URL, or
 *   - the raw file itself, streamed straight from local storage.
 * Requested as a blob either way so both shapes can be told apart from the
 * Content-Type without a second round trip.
 */
export async function downloadBackup(id) {
  const response = await axiosClient.get(`${BASE}${id}/download/`, { responseType: "blob" });

  const contentType = response.headers?.["content-type"] || "";
  if (contentType.includes("application/json")) {
    const text = await response.data.text();
    const { download_url: downloadUrl } = JSON.parse(text);
    window.open(downloadUrl, "_blank", "noopener,noreferrer");
    return;
  }

  const disposition = response.headers?.["content-disposition"] || "";
  const match = disposition.match(/filename="?([^"]+)"?/);
  const filename = match ? match[1] : `backup-${id}.dump`;

  const blobUrl = window.URL.createObjectURL(response.data);
  const link = document.createElement("a");
  link.href = blobUrl;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(blobUrl);
}

/**
 * Restore & Recovery -- separate top-level "/v1/core/restores/" prefix
 * (not nested under BASE) to avoid colliding with the backups/<id>/
 * router route -- see apps/core/urls.py for the full reasoning.
 */
const RESTORE_BASE = "/v1/core/restores/";

/**
 * Restore -> "Upload a backup". `file` is a browser File object. Never
 * trust the filename/extension client-side -- the backend re-validates
 * the actual bytes (magic header + structural check) regardless of what
 * this returns.
 */
export async function uploadBackup(file) {
  const formData = new FormData();
  formData.append("file", file);
  // axiosClient's instance defaults hard-code Content-Type: application/json;
  // setting it to undefined (not a string) lets axios/the browser negotiate
  // the correct multipart boundary itself -- same fix already used by
  // suppliersService.uploadSupplierDocument and friends.
  const response = await axiosClient.post(`${BASE}upload/`, formData, {
    headers: { "Content-Type": undefined },
  });
  return response.data;
}

/** Paginated restore history: { count, next, previous, results }. */
export async function listRestoreHistory(params = {}) {
  const response = await axiosClient.get(RESTORE_BASE, { params });
  return response.data;
}

/** One restore record -- poll this while status is pending/validating/safety_backup/restoring. */
export async function getRestoreRecord(id) {
  const response = await axiosClient.get(`${RESTORE_BASE}${id}/`);
  return response.data;
}

/**
 * Initiates a restore from `backupId`. Owner-OTP protected server-side
 * (apps.accounts.sensitive_actions.RESTORE_DATABASE) -- `config` is the
 * axios config override useOwnerVerifiedAction's `run()` supplies (empty
 * on the first attempt, then `{ headers: { "X-Owner-Verification-Token" } }`
 * on the retry after the Owner verifies). Returns the new RestoreRecord
 * (status "pending") immediately -- the actual safety-backup + pg_restore
 * finishes on the server in the background; poll getRestoreRecord()/
 * listRestoreHistory() for the final status.
 */
export async function initiateRestore(backupId, config = {}) {
  const response = await axiosClient.post(RESTORE_BASE, { backup_id: backupId }, config);
  return response.data;
}
