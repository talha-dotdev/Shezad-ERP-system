import { useCallback, useEffect, useState } from "react";
import * as twoFactorService from "../../api/twoFactorService.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import "./TwoFactorSettingsPage.css";

const METHOD_OPTIONS = [
  { value: "email", label: "Email code", helper: "A 6-digit code sent to your email." },
  { value: "app", label: "Authenticator app", helper: "Google Authenticator, Authy, or similar." },
  { value: "sms", label: "SMS code", helper: "Coming soon — behaves like email for now." },
];

/**
 * Phase 4 / Phase 12 UI — Settings > Two-Factor Authentication. Lets the
 * person enable/disable 2FA, pick a method, view/regenerate backup
 * codes, and manage trusted devices. Uses the existing design system
 * (surface/accent/etc CSS variables already defined globally) and
 * supports dark mode automatically, same as the rest of the app.
 */
export default function TwoFactorSettingsPage() {
  const [status, setStatus] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState("");

  const [setupMethod, setSetupMethod] = useState("email");
  const [appSecret, setAppSecret] = useState(null);
  const [enableCode, setEnableCode] = useState("");
  const [codeSent, setCodeSent] = useState(false);
  const [isBusy, setIsBusy] = useState(false);

  const [newBackupCodes, setNewBackupCodes] = useState(null);
  const [devices, setDevices] = useState([]);
  const [disablePassword, setDisablePassword] = useState("");
  const [showDisableForm, setShowDisableForm] = useState(false);

  const loadStatus = useCallback(async () => {
    try {
      const data = await twoFactorService.getStatus();
      setStatus(data);
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, "Couldn't load two-factor settings."));
    } finally {
      setIsLoading(false);
    }
  }, []);

  const loadDevices = useCallback(async () => {
    try {
      const data = await twoFactorService.listTrustedDevices();
      setDevices(data);
    } catch {
      // Non-critical for this page — leave the list empty rather than
      // blocking the rest of the settings from rendering.
    }
  }, []);

  useEffect(() => {
    loadStatus();
    loadDevices();
  }, [loadStatus, loadDevices]);

  async function handleStartAppSetup() {
    setIsBusy(true);
    setErrorMessage("");
    try {
      const data = await twoFactorService.setupAuthenticatorApp();
      setAppSecret(data);
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, "Couldn't start setup. Please try again."));
    } finally {
      setIsBusy(false);
    }
  }

  async function handleSendEmailCode() {
    setIsBusy(true);
    setErrorMessage("");
    try {
      await twoFactorService.sendEnableCode();
      setCodeSent(true);
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, "Couldn't send a code. Please try again."));
    } finally {
      setIsBusy(false);
    }
  }

  async function handleEnable(event) {
    event.preventDefault();
    setErrorMessage("");
    if (!enableCode.trim()) {
      setErrorMessage("Enter the verification code first.");
      return;
    }
    setIsBusy(true);
    try {
      const data = await twoFactorService.enable(setupMethod, enableCode.trim());
      setNewBackupCodes(data.backup_codes);
      setEnableCode("");
      setAppSecret(null);
      setCodeSent(false);
      await loadStatus();
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, "That code is incorrect or has expired."));
    } finally {
      setIsBusy(false);
    }
  }

  async function handleDisable(event) {
    event.preventDefault();
    setErrorMessage("");
    if (!disablePassword) {
      setErrorMessage("Enter your password to disable two-factor authentication.");
      return;
    }
    setIsBusy(true);
    try {
      await twoFactorService.disable(disablePassword);
      setDisablePassword("");
      setShowDisableForm(false);
      setNewBackupCodes(null);
      await loadStatus();
      await loadDevices();
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, "Incorrect password."));
    } finally {
      setIsBusy(false);
    }
  }

  async function handleRegenerateBackupCodes() {
    setIsBusy(true);
    setErrorMessage("");
    try {
      const data = await twoFactorService.regenerateBackupCodes();
      setNewBackupCodes(data.backup_codes);
      await loadStatus();
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, "Couldn't regenerate backup codes."));
    } finally {
      setIsBusy(false);
    }
  }

  async function handleRevokeDevice(deviceId) {
    setIsBusy(true);
    try {
      await twoFactorService.revokeTrustedDevice(deviceId);
      await loadDevices();
      await loadStatus();
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, "Couldn't revoke that device."));
    } finally {
      setIsBusy(false);
    }
  }

  if (isLoading) {
    return <div className="tfa-page tfa-page--loading">Loading security settings…</div>;
  }

  return (
    <div className="tfa-page">
      <h1 className="tfa-page__title">Two-Factor Authentication</h1>
      <p className="tfa-page__subtitle">
        Add a second step to sign-in, similar to how banking apps protect your account.
      </p>

      {errorMessage && (
        <p className="tfa-page__error" role="alert">
          {errorMessage}
        </p>
      )}

      {status?.is_enabled ? (
        <section className="tfa-card">
          <div className="tfa-card__status">
            <span className="tfa-badge tfa-badge--on">Enabled</span>
            <span className="tfa-card__method">
              Method: <strong>{status.preferred_method}</strong>
            </span>
          </div>
          <p className="tfa-card__meta">
            {status.backup_codes_remaining} unused backup code
            {status.backup_codes_remaining === 1 ? "" : "s"} remaining.
          </p>

          <div className="tfa-card__actions">
            <button
              type="button"
              className="tfa-button tfa-button--ghost"
              onClick={handleRegenerateBackupCodes}
              disabled={isBusy}
            >
              Regenerate backup codes
            </button>
            <button
              type="button"
              className="tfa-button tfa-button--danger"
              onClick={() => setShowDisableForm((prev) => !prev)}
              disabled={isBusy}
            >
              Disable 2FA
            </button>
          </div>

          {showDisableForm && (
            <form className="tfa-inline-form" onSubmit={handleDisable}>
              <label className="tfa-label" htmlFor="disable-password">
                Confirm your password
              </label>
              <input
                id="disable-password"
                type="password"
                className="tfa-input"
                value={disablePassword}
                onChange={(e) => setDisablePassword(e.target.value)}
                disabled={isBusy}
              />
              <button type="submit" className="tfa-button tfa-button--danger" disabled={isBusy}>
                Confirm disable
              </button>
            </form>
          )}
        </section>
      ) : (
        <section className="tfa-card">
          <div className="tfa-card__status">
            <span className="tfa-badge tfa-badge--off">Disabled</span>
          </div>

          <div className="tfa-method-options">
            {METHOD_OPTIONS.map((option) => (
              <label key={option.value} className="tfa-method-option">
                <input
                  type="radio"
                  name="tfa-method"
                  value={option.value}
                  checked={setupMethod === option.value}
                  onChange={() => {
                    setSetupMethod(option.value);
                    setAppSecret(null);
                    setCodeSent(false);
                    setEnableCode("");
                  }}
                  disabled={isBusy}
                />
                <span>
                  <strong>{option.label}</strong>
                  <span className="tfa-method-option__helper">{option.helper}</span>
                </span>
              </label>
            ))}
          </div>

          {setupMethod === "app" ? (
            <div className="tfa-setup-block">
              {!appSecret ? (
                <button
                  type="button"
                  className="tfa-button tfa-button--primary"
                  onClick={handleStartAppSetup}
                  disabled={isBusy}
                >
                  Generate secret
                </button>
              ) : (
                <div className="tfa-secret-box">
                  <p>Add this account to your authenticator app, then enter the 6-digit code it shows.</p>
                  <code className="tfa-secret-box__value">{appSecret.secret}</code>
                  <p className="tfa-secret-box__uri">{appSecret.otpauth_uri}</p>
                </div>
              )}
            </div>
          ) : (
            <div className="tfa-setup-block">
              <button
                type="button"
                className="tfa-button tfa-button--primary"
                onClick={handleSendEmailCode}
                disabled={isBusy}
              >
                {codeSent ? "Resend code" : "Send code to my email"}
              </button>
              {codeSent && <p className="tfa-setup-block__hint">Check your email for the code.</p>}
            </div>
          )}

          <form className="tfa-inline-form" onSubmit={handleEnable}>
            <label className="tfa-label" htmlFor="enable-code">
              Verification code
            </label>
            <input
              id="enable-code"
              type="text"
              inputMode="numeric"
              placeholder="123456"
              className="tfa-input tfa-input--mono"
              value={enableCode}
              onChange={(e) => setEnableCode(e.target.value)}
              disabled={isBusy}
            />
            <button type="submit" className="tfa-button tfa-button--primary" disabled={isBusy}>
              Enable two-factor authentication
            </button>
          </form>
        </section>
      )}

      {newBackupCodes && (
        <section className="tfa-card tfa-card--backup-codes">
          <h2 className="tfa-card__title">Save your backup codes</h2>
          <p className="tfa-card__meta">
            Each code works once, if you ever lose access to your normal 2FA method. This is the
            only time they'll be shown — store them somewhere safe.
          </p>
          <ul className="tfa-backup-codes">
            {newBackupCodes.map((code) => (
              <li key={code}>{code}</li>
            ))}
          </ul>
          <button
            type="button"
            className="tfa-button tfa-button--ghost"
            onClick={() => setNewBackupCodes(null)}
          >
            I've saved these codes
          </button>
        </section>
      )}

      <section className="tfa-card">
        <h2 className="tfa-card__title">Trusted devices</h2>
        {devices.length === 0 ? (
          <p className="tfa-card__meta">No trusted devices yet.</p>
        ) : (
          <ul className="tfa-devices">
            {devices.map((device) => (
              <li key={device.id} className="tfa-devices__item">
                <span>{device.label || "Unnamed device"}</span>
                <button
                  type="button"
                  className="tfa-button tfa-button--ghost tfa-button--small"
                  onClick={() => handleRevokeDevice(device.id)}
                  disabled={isBusy}
                >
                  Revoke
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
