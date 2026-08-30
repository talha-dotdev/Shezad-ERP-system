import { useCallback, useEffect, useRef, useState } from "react";
import {
  downloadBackup,
  getBackupSettings,
  getBackupStatus,
  getRestoreRecord,
  initiateRestore,
  listBackupHistory,
  listRestoreHistory,
  runBackupNow,
  updateBackupSettings,
  uploadBackup,
} from "../../api/backupService.js";
import { getApiErrorMessage, getApiFieldErrors } from "../../utils/apiError.js";
import { useToast } from "../../context/ToastContext.jsx";
import ConfirmDialog from "../../components/common/ConfirmDialog.jsx";
import OwnerVerificationDialog from "../../components/security/OwnerVerificationDialog.jsx";
import useOwnerVerifiedAction from "../../hooks/useOwnerVerifiedAction.js";
import StatusBadge from "../../components/common/StatusBadge.jsx";
import Pagination from "../../components/common/Pagination.jsx";
import "./BackupRecoverySection.css";

const FREQUENCY_OPTIONS = [
  { value: "daily", label: "Daily" },
  { value: "weekly", label: "Weekly" },
];

const DAY_OPTIONS = [
  { value: "monday", label: "Monday" },
  { value: "tuesday", label: "Tuesday" },
  { value: "wednesday", label: "Wednesday" },
  { value: "thursday", label: "Thursday" },
  { value: "friday", label: "Friday" },
  { value: "saturday", label: "Saturday" },
  { value: "sunday", label: "Sunday" },
];

const RETENTION_OPTIONS = [7, 14, 30, 60, 90];

const PAGE_SIZE = 10;

const STATUS_BADGE_VARIANT = {
  successful: "success",
  failed: "danger",
  running: "warning",
  pending: "neutral",
};

const STATUS_LABEL = {
  successful: "Successful",
  failed: "Failed",
  running: "Running",
  pending: "Pending",
};

function formatDateTime(iso) {
  if (!iso) return "—";
  return new Date(iso).toLocaleString(undefined, {
    day: "2-digit", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit",
  });
}

const IN_PROGRESS_STATUSES = new Set(["pending", "running"]);

// Restore & Recovery -----------------------------------------------------

// Mirrors apps.accounts.sensitive_actions.RESTORE_DATABASE exactly --
// this string is what gets sent to /v1/auth/owner-otp/request|verify/ and
// must match the backend's registered action code.
const RESTORE_DATABASE_ACTION = "backup.restore_database";

const RESTORE_CONFIRM_PHRASE = "RESTORE DATABASE";

const RESTORE_PAGE_SIZE = 5;

const RESTORE_STATUS_BADGE_VARIANT = {
  successful: "success",
  failed: "danger",
  restoring: "warning",
  safety_backup: "warning",
  validating: "warning",
  pending: "neutral",
};

const RESTORE_STATUS_LABEL = {
  successful: "Successful",
  failed: "Failed",
  restoring: "Restoring",
  safety_backup: "Creating Safety Backup",
  validating: "Validating",
  pending: "Pending",
};

const RESTORE_IN_PROGRESS_STATUSES = new Set([
  "pending", "validating", "safety_backup", "restoring",
]);

/**
 * Settings -> Backup & Recovery.
 *
 * Talks to apps.core.backup_views (see apps/core/urls.py: /v1/core/
 * backups/settings|status|run/ + the /v1/core/backups/ history router).
 * The owner only ever configures a *policy* here — the actual pg_dump/
 * upload always happens server-side (apps.core.backup.service.
 * BackupService), either from the server's own cron-triggered
 * run_scheduled_backups management command, or from a background thread
 * kicked off by "Backup Now" below. Nothing here performs a backup
 * itself; this component only reads status and calls the two write
 * endpoints (Save Settings / Backup Now).
 */
export default function BackupRecoverySection() {
  const { showToast } = useToast();

  const [settings, setSettings] = useState(null);
  const [status, setStatus] = useState(null);
  const [history, setHistory] = useState({ results: [], count: 0 });
  const [page, setPage] = useState(1);

  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState("");

  const [form, setForm] = useState(null);
  const [isDirty, setIsDirty] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});
  const [formError, setFormError] = useState("");
  const [isSaving, setIsSaving] = useState(false);

  const [isRunning, setIsRunning] = useState(false);
  const [confirmingRun, setConfirmingRun] = useState(false);
  const [runError, setRunError] = useState("");
  const pollRef = useRef(null);

  // Restore & Recovery -----------------------------------------------
  const ownerVerification = useOwnerVerifiedAction();
  const [restoreHistory, setRestoreHistory] = useState({ results: [], count: 0 });
  const [restorePage, setRestorePage] = useState(1);
  const [selectedBackupId, setSelectedBackupId] = useState("");
  const [confirmPhraseInput, setConfirmPhraseInput] = useState("");
  const [isUploading, setIsUploading] = useState(false);
  const [uploadError, setUploadError] = useState("");
  const [restoreError, setRestoreError] = useState("");
  const [activeRestore, setActiveRestore] = useState(null); // the RestoreRecord being polled, or null
  const restorePollRef = useRef(null);
  const fileInputRef = useRef(null);

  const loadRestoreHistory = useCallback(async (targetPage = 1) => {
    const data = await listRestoreHistory({ page: targetPage, page_size: RESTORE_PAGE_SIZE });
    setRestoreHistory(data);
    return data;
  }, []);

  const loadAll = useCallback(async (targetPage = 1) => {
    const [settingsData, statusData, historyData] = await Promise.all([
      getBackupSettings(),
      getBackupStatus(),
      listBackupHistory({ page: targetPage, page_size: PAGE_SIZE }),
    ]);
    setSettings(settingsData);
    setStatus(statusData);
    setHistory(historyData);
    return { settingsData, statusData };
  }, []);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      setIsLoading(true);
      setLoadError("");
      try {
        const { settingsData, statusData } = await loadAll(1);
        const restoreData = await loadRestoreHistory(1);
        if (cancelled) return;
        setForm(settingsData);
        // Picks polling back up if the page loads/refreshes while a
        // backup kicked off elsewhere (another tab, or the scheduler)
        // is still in flight.
        if (statusData.last_backup && IN_PROGRESS_STATUSES.has(statusData.last_backup.status)) {
          setIsRunning(true);
        }
        // Same idea for a restore that's still in flight (e.g. the owner
        // refreshed mid-restore) — pick the most recent one back up.
        const mostRecentRestore = restoreData.results?.[0];
        if (mostRecentRestore && RESTORE_IN_PROGRESS_STATUSES.has(mostRecentRestore.status)) {
          setActiveRestore(mostRecentRestore);
        }
      } catch (error) {
        if (!cancelled) setLoadError(getApiErrorMessage(error, "Couldn't load backup settings."));
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    })();
    return () => { cancelled = true; };
  }, [loadAll, loadRestoreHistory]);

  // Poll while a backup is pending/running so "Backup Now" and the
  // scheduler both resolve to Successful/Failed without a manual refresh
  // — the actual backup runs server-side regardless of whether anyone is
  // watching (see the component docstring above).
  useEffect(() => {
    if (!isRunning) return undefined;

    pollRef.current = setInterval(async () => {
      try {
        const statusData = await getBackupStatus();
        setStatus(statusData);
        if (!statusData.last_backup || !IN_PROGRESS_STATUSES.has(statusData.last_backup.status)) {
          setIsRunning(false);
          const historyData = await listBackupHistory({ page: 1, page_size: PAGE_SIZE });
          setHistory(historyData);
          setPage(1);
          if (statusData.last_backup?.status === "successful") {
            showToast("Backup completed successfully.");
          } else if (statusData.last_backup?.status === "failed") {
            showToast(statusData.last_backup.error_message || "Backup failed.", { variant: "error" });
          }
        }
      } catch {
        // Transient poll failure — try again on the next tick rather than
        // surfacing a toast for every missed poll.
      }
    }, 3000);

    return () => clearInterval(pollRef.current);
  }, [isRunning, showToast]);

  // Poll while a restore is in progress (pending/validating/safety_backup/
  // restoring) — mirrors the backup-polling effect above, keyed off a
  // stable id rather than the whole (re-created-every-tick) record object
  // so the interval itself isn't torn down and rebuilt on every poll.
  const activeRestoreId = activeRestore && RESTORE_IN_PROGRESS_STATUSES.has(activeRestore.status)
    ? activeRestore.id
    : null;

  useEffect(() => {
    if (!activeRestoreId) return undefined;

    restorePollRef.current = setInterval(async () => {
      try {
        const updated = await getRestoreRecord(activeRestoreId);
        if (!RESTORE_IN_PROGRESS_STATUSES.has(updated.status)) {
          setActiveRestore(updated);
          await loadRestoreHistory(1);
          setRestorePage(1);
          if (updated.status === "successful") {
            showToast("Restore completed successfully.");
          } else if (updated.status === "failed") {
            showToast(updated.error_message || "Restore failed.", { variant: "error" });
          }
          // Business data may have just changed underneath the whole app
          // (that's the point of a restore) — refresh backup settings/
          // status/history too so this page doesn't show stale info.
          await loadAll(1);
          setPage(1);
        } else {
          setActiveRestore(updated);
        }
      } catch {
        // Transient poll failure — try again next tick.
      }
    }, 3000);

    return () => clearInterval(restorePollRef.current);
  }, [activeRestoreId, loadAll, loadRestoreHistory, showToast]);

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

  async function handleSave(event) {
    event.preventDefault();
    setFormError("");
    setIsSaving(true);
    try {
      const saved = await updateBackupSettings(form);
      setSettings(saved);
      setForm(saved);
      setIsDirty(false);
      showToast("Backup settings saved.");
      const statusData = await getBackupStatus();
      setStatus(statusData);
    } catch (error) {
      setFormError(getApiErrorMessage(error, "Couldn't save backup settings."));
      setFieldErrors(getApiFieldErrors(error) || {});
    } finally {
      setIsSaving(false);
    }
  }

  async function handleConfirmRun() {
    setConfirmingRun(false);
    setRunError("");
    try {
      await runBackupNow();
      setIsRunning(true);
      showToast("Backup started…");
    } catch (error) {
      setRunError(getApiErrorMessage(error, "Couldn't start a backup right now."));
    }
  }

  async function handleDownload(id) {
    try {
      await downloadBackup(id);
    } catch (error) {
      showToast(getApiErrorMessage(error, "Couldn't download this backup."), { variant: "error" });
    }
  }

  async function handlePageChange(nextPage) {
    setPage(nextPage);
    try {
      const historyData = await listBackupHistory({ page: nextPage, page_size: PAGE_SIZE });
      setHistory(historyData);
    } catch (error) {
      showToast(getApiErrorMessage(error, "Couldn't load backup history."), { variant: "error" });
    }
  }

  // Restore & Recovery ---------------------------------------------------

  async function handleRestorePageChange(nextPage) {
    setRestorePage(nextPage);
    try {
      await loadRestoreHistory(nextPage);
    } catch (error) {
      showToast(getApiErrorMessage(error, "Couldn't load restore history."), { variant: "error" });
    }
  }

  async function handleUploadClick() {
    fileInputRef.current?.click();
  }

  async function handleFileSelected(event) {
    const file = event.target.files?.[0];
    event.target.value = ""; // allow re-selecting the same file next time
    if (!file) return;

    setIsUploading(true);
    setUploadError("");
    try {
      const uploaded = await uploadBackup(file);
      showToast("Backup uploaded.");
      await loadBackupHistoryOnly();
      setSelectedBackupId(uploaded.id);
    } catch (error) {
      setUploadError(getApiErrorMessage(error, "Couldn't upload this file — it may not be a valid PostgreSQL backup."));
    } finally {
      setIsUploading(false);
    }
  }

  async function loadBackupHistoryOnly() {
    const historyData = await listBackupHistory({ page: 1, page_size: PAGE_SIZE });
    setHistory(historyData);
    setPage(1);
  }

  async function handleInitiateRestore() {
    if (!selectedBackupId || confirmPhraseInput.trim() !== RESTORE_CONFIRM_PHRASE) return;
    setRestoreError("");

    const selectedBackup = history.results.find((record) => record.id === selectedBackupId);
    const label = `restore the database from the backup created ${
      selectedBackup ? formatDateTime(selectedBackup.created_at) : "you selected"
    } — this can replace current ERP data`;

    try {
      const record = await ownerVerification.run(
        RESTORE_DATABASE_ACTION,
        selectedBackupId,
        label,
        (config) => initiateRestore(selectedBackupId, config),
      );
      setActiveRestore(record);
      setConfirmPhraseInput("");
      showToast("Restore started…");
    } catch (error) {
      if (error?.message === "Verification cancelled.") return;
      setRestoreError(getApiErrorMessage(error, "Couldn't start the restore right now."));
    }
  }

  if (isLoading) {
    return (
      <div className="settings-card">
        <h2 className="settings-card__title">Backup &amp; Recovery</h2>
        <p className="settings-card__description">Loading…</p>
      </div>
    );
  }

  if (loadError) {
    return (
      <div className="settings-card">
        <h2 className="settings-card__title">Backup &amp; Recovery</h2>
        <p className="settings-page__error">{loadError}</p>
      </div>
    );
  }

  const lastBackup = status?.last_backup;
  const runInProgress = isRunning || (lastBackup && IN_PROGRESS_STATUSES.has(lastBackup.status));

  return (
    <>
      <div className="settings-card">
        <h2 className="settings-card__title">Backup &amp; Recovery</h2>
        <p className="settings-card__description">
          Configure automatic database backups. The actual backup runs on the server according to
          this schedule — it doesn&rsquo;t depend on this browser or computer staying open.
        </p>

        <form onSubmit={handleSave} noValidate>
          <div className="settings-form__grid">
            <label className="settings-checkbox">
              <input
                type="checkbox"
                checked={form.enabled}
                onChange={(event) => updateField("enabled", event.target.checked)}
              />
              Automatic backups enabled
            </label>

            <div className="form-field">
              <label className="form-field__label" htmlFor="backup-frequency">Frequency</label>
              <select
                id="backup-frequency"
                className="form-select"
                value={form.frequency}
                onChange={(event) => updateField("frequency", event.target.value)}
              >
                {FREQUENCY_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>{option.label}</option>
                ))}
              </select>
            </div>

            <div className={`form-field ${fieldErrors.time ? "form-field--invalid" : ""}`}>
              <label className="form-field__label" htmlFor="backup-time">Backup time</label>
              <input
                id="backup-time"
                type="time"
                className="form-input"
                value={form.time}
                onChange={(event) => updateField("time", event.target.value)}
              />
              {fieldErrors.time && <span className="form-field__error">{fieldErrors.time}</span>}
            </div>

            {form.frequency === "weekly" && (
              <div className={`form-field ${fieldErrors.day_of_week ? "form-field--invalid" : ""}`}>
                <label className="form-field__label" htmlFor="backup-day">Weekly day</label>
                <select
                  id="backup-day"
                  className="form-select"
                  value={form.day_of_week || "sunday"}
                  onChange={(event) => updateField("day_of_week", event.target.value)}
                >
                  {DAY_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>{option.label}</option>
                  ))}
                </select>
                {fieldErrors.day_of_week && (
                  <span className="form-field__error">{fieldErrors.day_of_week}</span>
                )}
              </div>
            )}

            <div className={`form-field ${fieldErrors.retention_days ? "form-field--invalid" : ""}`}>
              <label className="form-field__label" htmlFor="backup-retention">Retention</label>
              <select
                id="backup-retention"
                className="form-select"
                value={form.retention_days}
                onChange={(event) => updateField("retention_days", Number(event.target.value))}
              >
                {RETENTION_OPTIONS.map((days) => (
                  <option key={days} value={days}>{days} days</option>
                ))}
              </select>
              {fieldErrors.retention_days && (
                <span className="form-field__error">{fieldErrors.retention_days}</span>
              )}
            </div>
          </div>

          {formError && <p className="settings-page__error">{formError}</p>}

          <div className="settings-form__actions">
            {isDirty && <span className="settings-form__unsaved">Unsaved changes</span>}
            <button type="submit" className="btn btn--primary" disabled={isSaving || !isDirty}>
              {isSaving ? "Saving…" : "Save Settings"}
            </button>
          </div>
        </form>
      </div>

      <div className="settings-card backup-status">
        <h2 className="settings-card__title">Backup Status</h2>

        <div className="backup-status__grid">
          <div className="backup-status__item">
            <span className="backup-status__label">Last Backup</span>
            {lastBackup ? (
              <span className="backup-status__value">
                <StatusBadge variant={STATUS_BADGE_VARIANT[lastBackup.status] || "neutral"}>
                  {STATUS_LABEL[lastBackup.status] || lastBackup.status}
                </StatusBadge>
                <span className="backup-status__timestamp">{formatDateTime(lastBackup.created_at)}</span>
              </span>
            ) : (
              <span className="backup-status__value backup-status__value--muted">No backups yet</span>
            )}
          </div>

          <div className="backup-status__item">
            <span className="backup-status__label">Next Backup</span>
            <span className="backup-status__value">
              {status?.automatic_backups_enabled && status?.next_scheduled_at
                ? formatDateTime(status.next_scheduled_at)
                : "Automatic backups are off"}
            </span>
          </div>
        </div>

        {lastBackup?.status === "failed" && lastBackup.error_message && (
          <p className="settings-page__error">{lastBackup.error_message}</p>
        )}
        {runError && <p className="settings-page__error">{runError}</p>}

        <div className="settings-form__actions">
          {runInProgress && <span className="settings-form__unsaved">Backup in progress…</span>}
          <button
            type="button"
            className="btn btn--primary"
            disabled={runInProgress}
            onClick={() => setConfirmingRun(true)}
          >
            {runInProgress ? "Backing up…" : "Backup Now"}
          </button>
        </div>
      </div>

      <div className="settings-card">
        <h2 className="settings-card__title">Backup History</h2>

        {history.results.length === 0 ? (
          <p className="settings-card__description">No backups have run yet.</p>
        ) : (
          <>
            <table className="backup-history__table">
              <thead>
                <tr>
                  <th>Date/Time</th>
                  <th>Type</th>
                  <th>Status</th>
                  <th>Size</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {history.results.map((record) => (
                  <tr key={record.id}>
                    <td>{formatDateTime(record.created_at)}</td>
                    <td className="backup-history__type">
                      {record.backup_type === "automatic" ? "Automatic" : "Manual"}
                    </td>
                    <td>
                      <StatusBadge variant={STATUS_BADGE_VARIANT[record.status] || "neutral"}>
                        {STATUS_LABEL[record.status] || record.status}
                      </StatusBadge>
                    </td>
                    <td className="backup-history__size">{record.file_size_display || "—"}</td>
                    <td className="backup-history__actions">
                      {record.can_download && (
                        <button
                          type="button"
                          className="btn btn--secondary btn--sm"
                          onClick={() => handleDownload(record.id)}
                        >
                          Download
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <Pagination page={page} pageSize={PAGE_SIZE} count={history.count} onPageChange={handlePageChange} />
          </>
        )}
      </div>

      <div className="settings-card">
        <h2 className="settings-card__title">Restore Database</h2>
        <p className="settings-card__description">
          Restore replaces current ERP data with the contents of a backup. A fresh safety backup
          of what&rsquo;s live right now is created and verified automatically before anything is
          touched — if that safety step fails for any reason, the restore is cancelled and nothing
          changes.
        </p>

        <div className="restore-panel__grid">
          <div className="form-field">
            <label className="form-field__label" htmlFor="restore-backup-select">Select backup</label>
            <select
              id="restore-backup-select"
              className="form-select"
              value={selectedBackupId}
              onChange={(event) => { setSelectedBackupId(event.target.value); setConfirmPhraseInput(""); }}
              disabled={Boolean(activeRestoreId)}
            >
              <option value="">Choose a backup…</option>
              {history.results
                .filter((record) => record.status === "successful")
                .map((record) => (
                  <option key={record.id} value={record.id}>
                    {formatDateTime(record.created_at)} — {record.backup_type} ({record.file_size_display || "size unknown"})
                  </option>
                ))}
            </select>
          </div>

          <div className="restore-panel__upload">
            <input
              ref={fileInputRef}
              type="file"
              accept=".dump"
              className="restore-panel__file-input"
              onChange={handleFileSelected}
            />
            <button
              type="button"
              className="btn btn--secondary"
              onClick={handleUploadClick}
              disabled={isUploading || Boolean(activeRestoreId)}
            >
              {isUploading ? "Uploading…" : "Upload a backup"}
            </button>
          </div>
        </div>

        {uploadError && <p className="settings-page__error">{uploadError}</p>}

        {selectedBackupId && !activeRestoreId && (() => {
          const selectedBackup = history.results.find((record) => record.id === selectedBackupId);
          return (
            <div className="restore-panel__preview">
              <div className="backup-status__grid">
                <div className="backup-status__item">
                  <span className="backup-status__label">Backup</span>
                  <span className="backup-status__value">
                    {selectedBackup ? formatDateTime(selectedBackup.created_at) : "—"}
                  </span>
                </div>
                <div className="backup-status__item">
                  <span className="backup-status__label">Size</span>
                  <span className="backup-status__value">{selectedBackup?.file_size_display || "—"}</span>
                </div>
                <div className="backup-status__item">
                  <span className="backup-status__label">Type</span>
                  <span className="backup-status__value">
                    {selectedBackup?.backup_type === "automatic" ? "Automatic"
                      : selectedBackup?.backup_type === "uploaded" ? "Uploaded" : "Manual"}
                  </span>
                </div>
                <div className="backup-status__item">
                  <span className="backup-status__label">Status</span>
                  <span className="backup-status__value">
                    <StatusBadge variant="success">Valid</StatusBadge>
                  </span>
                </div>
              </div>

              <p className="restore-panel__warning">
                <strong>Warning:</strong> restoring this backup can replace current ERP data. Any
                data created after this backup was taken may be lost from live use (a safety backup
                of the current state is still taken automatically first — see below).
              </p>

              <div className="form-field">
                <label className="form-field__label" htmlFor="restore-confirm-phrase">
                  Type <strong>{RESTORE_CONFIRM_PHRASE}</strong> to confirm
                </label>
                <input
                  id="restore-confirm-phrase"
                  type="text"
                  className="form-input"
                  value={confirmPhraseInput}
                  onChange={(event) => setConfirmPhraseInput(event.target.value)}
                  placeholder={RESTORE_CONFIRM_PHRASE}
                  autoComplete="off"
                />
              </div>

              {restoreError && <p className="settings-page__error">{restoreError}</p>}

              <div className="settings-form__actions">
                <button
                  type="button"
                  className="btn btn--danger"
                  disabled={confirmPhraseInput.trim() !== RESTORE_CONFIRM_PHRASE}
                  onClick={handleInitiateRestore}
                >
                  Restore Database
                </button>
              </div>
            </div>
          );
        })()}

        {activeRestoreId && activeRestore && (
          <div className="restore-panel__progress">
            <StatusBadge variant={RESTORE_STATUS_BADGE_VARIANT[activeRestore.status] || "neutral"}>
              {RESTORE_STATUS_LABEL[activeRestore.status] || activeRestore.status}
            </StatusBadge>
            <span>Restoring… this page will update automatically.</span>
          </div>
        )}

        {restoreHistory.results.length > 0 && (
          <>
            <h3 className="restore-panel__history-title">Restore History</h3>
            <table className="backup-history__table">
              <thead>
                <tr>
                  <th>Date/Time</th>
                  <th>Source Backup</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {restoreHistory.results.map((record) => (
                  <tr key={record.id}>
                    <td>{formatDateTime(record.created_at)}</td>
                    <td>{record.source_backup ? formatDateTime(record.source_backup.created_at) : "—"}</td>
                    <td>
                      <StatusBadge variant={RESTORE_STATUS_BADGE_VARIANT[record.status] || "neutral"}>
                        {RESTORE_STATUS_LABEL[record.status] || record.status}
                      </StatusBadge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <Pagination
              page={restorePage}
              pageSize={RESTORE_PAGE_SIZE}
              count={restoreHistory.count}
              onPageChange={handleRestorePageChange}
            />
          </>
        )}
      </div>

      <OwnerVerificationDialog
        open={Boolean(ownerVerification.pending)}
        action={ownerVerification.pending?.action}
        targetId={ownerVerification.pending?.targetId}
        label={ownerVerification.pending?.label}
        onVerified={ownerVerification.handleVerified}
        onCancel={ownerVerification.cancel}
      />

      <ConfirmDialog
        open={confirmingRun}
        title="Start a backup now?"
        message="This creates a full database backup in the background. You can keep working while it runs."
        confirmLabel="Backup Now"
        tone="primary"
        onConfirm={handleConfirmRun}
        onCancel={() => setConfirmingRun(false)}
      />
    </>
  );
}
