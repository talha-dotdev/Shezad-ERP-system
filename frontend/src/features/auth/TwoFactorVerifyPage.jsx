import { useState } from "react";
import { useLocation, useNavigate, Navigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext.jsx";
import { getApiErrorMessage } from "../../utils/apiError.js";
import "./LoginPage.css";
import AuthBrandPanel from "./AuthBrandPanel.jsx";

const METHOD_LABELS = {
  email: "the code we emailed you",
  sms: "the code we texted you",
  app: "your authenticator app",
};

/**
 * Phase 4 — Login step 2. Reached only via LoginPage navigating here
 * with { preAuthToken, method, rememberMe } in router state once
 * phone+password checked out but the account has 2FA enabled — there is
 * no direct URL entry point, since a pre_auth_token is required and
 * those are only ever issued by LoginView.
 */
export default function TwoFactorVerifyPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const { verifyTwoFactor, resendTwoFactorLoginCode } = useAuth();

  const { preAuthToken, method, rememberMe } = location.state || {};

  const [code, setCode] = useState("");
  const [useBackupCode, setUseBackupCode] = useState(false);
  const [trustDevice, setTrustDevice] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [resendState, setResendState] = useState("idle"); // idle | sending | sent

  // No pending challenge (e.g. page refreshed directly on this URL) —
  // there's nothing to verify, so send the person back to sign in again.
  if (!preAuthToken) {
    return <Navigate to="/login" replace />;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setErrorMessage("");

    if (!code.trim()) {
      setErrorMessage(useBackupCode ? "Enter a backup code." : "Enter the 6-digit code.");
      return;
    }

    setIsSubmitting(true);
    try {
      await verifyTwoFactor({
        preAuthToken,
        code: useBackupCode ? undefined : code.trim(),
        backupCode: useBackupCode ? code.trim() : undefined,
        trustDevice,
        deviceLabel: typeof navigator !== "undefined" ? navigator.userAgent.slice(0, 200) : "",
        rememberMe,
      });
      navigate("/dashboard", { replace: true });
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, "That code is incorrect or has expired."));
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleResend() {
    setResendState("sending");
    setErrorMessage("");
    try {
      await resendTwoFactorLoginCode(preAuthToken);
      setResendState("sent");
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, "Couldn't resend the code. Please try again."));
      setResendState("idle");
    }
  }

  return (
    <div className="login-screen">
      <div className="login-shell">
        <AuthBrandPanel />

      <div className="login-card">
        <div className="login-card__gauge" aria-hidden="true" />
        <div className="login-card__body">
          <div className="login-card__brand">
            <span className="login-card__brand-mark">SE</span>
            <div>
              <p className="login-card__brand-name">Shezad Enterprise</p>
              <p className="login-card__brand-tagline">Iron &amp; Metal Recycling ERP</p>
            </div>
          </div>

          <form className="login-form" onSubmit={handleSubmit} noValidate>
            <h1 className="login-form__title">Verify it's you</h1>
            <p className="login-form__subtitle">
              {useBackupCode
                ? "Enter one of your unused backup codes."
                : `Enter the 6-digit code from ${METHOD_LABELS[method] || "your 2FA method"}.`}
            </p>

            <label className="login-form__label" htmlFor="code">
              {useBackupCode ? "Backup code" : "Verification code"}
            </label>
            <input
              id="code"
              name="code"
              type="text"
              inputMode={useBackupCode ? "text" : "numeric"}
              autoComplete="one-time-code"
              placeholder={useBackupCode ? "ab12-cd34" : "123456"}
              className="login-form__input login-form__input--mono"
              value={code}
              onChange={(e) => setCode(e.target.value)}
              autoFocus
              required
              disabled={isSubmitting}
            />

            {!useBackupCode && method !== "app" && (
              <button
                type="button"
                className="login-form__link login-form__link--button"
                onClick={handleResend}
                disabled={isSubmitting || resendState === "sending"}
              >
                {resendState === "sent"
                  ? "Code resent — check your email"
                  : resendState === "sending"
                  ? "Sending…"
                  : "Didn't get a code? Resend"}
              </button>
            )}

            <button
              type="button"
              className="login-form__link login-form__link--button"
              onClick={() => {
                setUseBackupCode((prev) => !prev);
                setCode("");
                setErrorMessage("");
              }}
              disabled={isSubmitting}
            >
              {useBackupCode ? "Use my verification code instead" : "Use a backup code instead"}
            </button>

            <label className="login-form__remember">
              <input
                type="checkbox"
                checked={trustDevice}
                onChange={(e) => setTrustDevice(e.target.checked)}
                disabled={isSubmitting}
              />
              <span>Remember this device for 30 days</span>
            </label>

            {errorMessage && (
              <p className="login-form__error" role="alert">
                {errorMessage}
              </p>
            )}

            <button type="submit" className="login-form__submit" disabled={isSubmitting}>
              {isSubmitting ? (
                <span className="login-form__submit-content">
                  <span className="login-form__spinner" aria-hidden="true" />
                  Verifying…
                </span>
              ) : (
                "Verify"
              )}
            </button>
          </form>
        </div>
      </div>
      </div>
    </div>
  );
}
