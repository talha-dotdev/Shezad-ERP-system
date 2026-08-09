import { useCallback, useEffect, useState } from "react";
import * as sessionService from "../../api/sessionService.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import { useAuth } from "../../context/AuthContext.jsx";
import "./SessionsPage.css";

function formatDateTime(value) {
  if (!value) return "—";
  try {
    return new Date(value).toLocaleString(undefined, {
      dateStyle: "medium",
      timeStyle: "short",
    });
  } catch {
    return value;
  }
}

/**
 * Phase 7 — Session Management (Settings > Active Sessions).
 *
 * Lists every device/browser currently signed in to this account (see
 * apps.accounts.views.SessionListView), with a per-device "Log out" and
 * a "Log out all other devices" bulk action — mirrors the same pattern
 * TwoFactorSettingsPage already uses for trusted devices, just for
 * actual signed-in sessions rather than 2FA-challenge-skipping.
 */
export default function SessionsPage() {
  const { logout } = useAuth();

  const [sessions, setSessions] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState("");
  const [busySessionId, setBusySessionId] = useState(null);
  const [isRevokingAll, setIsRevokingAll] = useState(false);
  const [infoMessage, setInfoMessage] = useState("");

  const loadSessions = useCallback(async () => {
    setIsLoading(true);
    setErrorMessage("");
    try {
      const data = await sessionService.listSessions();
      setSessions(data);
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, "Couldn't load your active sessions."));
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSessions();
  }, [loadSessions]);

  async function handleRevoke(session) {
    setErrorMessage("");
    setInfoMessage("");
    setBusySessionId(session.id);
    try {
      await sessionService.revokeSession(session.id);
      if (session.is_current) {
        // Revoking the session making this very request logs the
        // person out locally too — there's no valid token left to keep
        // using, so reflect that immediately rather than leaving a
        // dead session in local state.
        await logout();
        return;
      }
      setSessions((prev) => prev.filter((s) => s.id !== session.id));
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, "Couldn't log out that device."));
    } finally {
      setBusySessionId(null);
    }
  }

  async function handleRevokeAllOthers() {
    setErrorMessage("");
    setInfoMessage("");
    setIsRevokingAll(true);
    try {
      const result = await sessionService.revokeAllSessions(true);
      setInfoMessage(
        result.revoked > 0
          ? `Logged out ${result.revoked} other device${result.revoked === 1 ? "" : "s"}.`
          : "No other devices were signed in."
      );
      await loadSessions();
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, "Couldn't log out other devices."));
    } finally {
      setIsRevokingAll(false);
    }
  }

  const otherSessionsCount = sessions.filter((s) => !s.is_current).length;

  if (isLoading) {
    return <div className="tfa-page tfa-page--loading">Loading your active sessions…</div>;
  }

  return (
    <div className="tfa-page">
      <h1 className="tfa-page__title">Active Sessions</h1>
      <p className="tfa-page__subtitle">
        Everywhere you&apos;re currently signed in. If you don&apos;t recognize a device,
        log it out.
      </p>

      {errorMessage && (
        <p className="tfa-page__error" role="alert">
          {errorMessage}
        </p>
      )}
      {infoMessage && <p className="sessions-page__info">{infoMessage}</p>}

      <section className="tfa-card">
        <div className="sessions-page__header">
          <h2 className="tfa-card__title">Devices ({sessions.length})</h2>
          <button
            type="button"
            className="tfa-button tfa-button--ghost"
            onClick={handleRevokeAllOthers}
            disabled={isRevokingAll || otherSessionsCount === 0}
          >
            {isRevokingAll ? "Logging out…" : "Log out all other devices"}
          </button>
        </div>

        {sessions.length === 0 ? (
          <p className="tfa-card__meta">No active sessions found.</p>
        ) : (
          <ul className="sessions-page__list">
            {sessions.map((session) => (
              <li key={session.id} className="sessions-page__item">
                <div className="sessions-page__item-main">
                  <span className="sessions-page__device">
                    {session.device_label || `${session.browser} on ${session.operating_system}`}
                    {session.is_current && (
                      <span className="sessions-page__badge">This device</span>
                    )}
                  </span>
                  <span className="sessions-page__meta">
                    {session.ip_address || "Unknown IP"} · Last active{" "}
                    {formatDateTime(session.last_seen_at)}
                  </span>
                </div>
                <button
                  type="button"
                  className="tfa-button tfa-button--danger"
                  onClick={() => handleRevoke(session)}
                  disabled={busySessionId === session.id}
                >
                  {busySessionId === session.id
                    ? "Logging out…"
                    : session.is_current
                    ? "Log out this device"
                    : "Log out"}
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
