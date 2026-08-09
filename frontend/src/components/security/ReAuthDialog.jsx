import { useEffect, useState } from "react";
import * as reauthService from "../../api/reauthService.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import "./ReAuthDialog.css";

/**
 * Phase 5 — Re-authentication ("step-up verification") modal. Shown by
 * useStepUpGuard.js in front of a sensitive page (Customers, and
 * whichever future modules adopt the same scope string) whenever no
 * still-valid step-up token exists for that scope. Supports password
 * and, if the account has 2FA enabled, a one-time code — mirroring the
 * SRS Phase 5 "Password OR OTP OR Both (configurable)" requirement via
 * `requireBoth` from GET /v1/auth/reauth/methods/.
 */
export default function ReAuthDialog({ open, scope, label, onVerified, onCancel }) {
  const [methods, setMethods] = useState(["password"]);
  const [requireBoth, setRequireBoth] = useState(false);
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isSendingCode, setIsSendingCode] = useState(false);
  const [codeSent, setCodeSent] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");

  useEffect(() => {
    if (!open) return;
    setPassword("");
    setCode("");
    setErrorMessage("");
    setCodeSent(false);
    reauthService
      .getMethods()
      .then((data) => {
        setMethods(data.methods || ["password"]);
        setRequireBoth(Boolean(data.require_both));
      })
      .catch(() => setMethods(["password"]));
  }, [open]);

  if (!open) return null;

  const hasOtp = methods.includes("otp");

  async function handleSendCode() {
    setIsSendingCode(true);
    setErrorMessage("");
    try {
      await reauthService.sendReauthCode();
      setCodeSent(true);
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, "Couldn't send a code. Please try again."));
    } finally {
      setIsSendingCode(false);
    }
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setErrorMessage("");

    if (requireBoth && (!password || !code)) {
      setErrorMessage("Enter both your password and a verification code.");
      return;
    }
    if (!requireBoth && !password && !code) {
      setErrorMessage("Enter your password or a verification code.");
      return;
    }

    setIsSubmitting(true);
    try {
      await reauthService.verify({
        scope,
        password: password || undefined,
        code: !requireBoth || code ? code || undefined : undefined,
      });
      onVerified();
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, "Verification failed. Please try again."));
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="reauth-dialog__overlay" role="presentation">
      <div
        className="reauth-dialog"
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="reauth-dialog-title"
      >
        <div className="reauth-dialog__icon" aria-hidden="true">
          🔒
        </div>
        <h2 id="reauth-dialog-title" className="reauth-dialog__title">
          Verify it's you
        </h2>
        <p className="reauth-dialog__message">
          {label} contains sensitive data — please confirm your identity again
          before continuing.
        </p>

        <form onSubmit={handleSubmit} noValidate>
          <label className="reauth-dialog__label" htmlFor="reauth-password">
            Password
          </label>
          <div className="reauth-dialog__password-wrap">
            <input
              id="reauth-password"
              type={showPassword ? "text" : "password"}
              autoComplete="current-password"
              className="reauth-dialog__input"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoFocus
              disabled={isSubmitting}
            />
            <button
              type="button"
              className="reauth-dialog__toggle-visibility"
              onClick={() => setShowPassword((prev) => !prev)}
              disabled={isSubmitting}
              aria-label={showPassword ? "Hide password" : "Show password"}
            >
              {showPassword ? "Hide" : "Show"}
            </button>
          </div>

          {hasOtp && (
            <>
              <div className="reauth-dialog__divider">
                {requireBoth ? "and" : "or"} a verification code
              </div>
              <label className="reauth-dialog__label" htmlFor="reauth-code">
                Verification code
              </label>
              <input
                id="reauth-code"
                type="text"
                inputMode="numeric"
                autoComplete="one-time-code"
                placeholder="123456"
                className="reauth-dialog__input reauth-dialog__input--mono"
                value={code}
                onChange={(e) => setCode(e.target.value)}
                disabled={isSubmitting}
              />
              <button
                type="button"
                className="reauth-dialog__resend"
                onClick={handleSendCode}
                disabled={isSendingCode || isSubmitting}
              >
                {codeSent ? "Code sent — check your email" : isSendingCode ? "Sending…" : "Email me a code"}
              </button>
            </>
          )}

          {errorMessage && (
            <p className="reauth-dialog__error" role="alert">
              {errorMessage}
            </p>
          )}

          <div className="reauth-dialog__actions">
            <button
              type="button"
              className="reauth-dialog__button reauth-dialog__button--ghost"
              onClick={onCancel}
              disabled={isSubmitting}
            >
              Cancel
            </button>
            <button
              type="submit"
              className="reauth-dialog__button reauth-dialog__button--primary"
              disabled={isSubmitting}
            >
              {isSubmitting ? "Verifying…" : "Verify"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
