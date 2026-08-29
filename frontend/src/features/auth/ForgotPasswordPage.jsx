import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  requestPasswordReset,
  verifyPasswordResetOtp,
  confirmPasswordReset,
} from "../../api/authService.js";
import { getApiErrorMessage, getApiFieldErrors } from "../../utils/apiError.js";
import "./LoginPage.css";
import AuthBrandPanel from "./AuthBrandPanel.jsx";

const RESEND_COOLDOWN_SECONDS = 60;
const STRENGTH_LABELS = ["Very weak", "Weak", "Fair", "Good", "Strong"];

/** Masks an email for display ("u***@gmail.com") purely client-side, from
 * what the person themselves just typed — never confirmed by the server,
 * which always returns the same generic response whether or not the
 * identifier matched an account (see ForgotPasswordSerializer). Phone
 * numbers are shown as-is; there's nothing to mask about "did you get a
 * text" here since no text is sent. */
function maskIdentifierForDisplay(identifier) {
  if (!identifier.includes("@")) return identifier;
  const [local, domain] = identifier.split("@");
  if (!domain) return identifier;
  const masked =
    local.length <= 2 ? `${local[0] || ""}*` : `${local[0]}${"*".repeat(local.length - 2)}${local[local.length - 1]}`;
  return `${masked}@${domain}`;
}

/** Simple heuristic strength score (0-4) — length + character variety.
 * Not a substitute for the backend's real validators (Django's
 * AUTH_PASSWORD_VALIDATORS, applied server-side in
 * PasswordResetConfirmSerializer); this is just an in-the-moment nudge
 * while typing. */
function scorePasswordStrength(value) {
  if (!value) return 0;
  let score = 0;
  if (value.length >= 8) score += 1;
  if (value.length >= 12) score += 1;
  if (/[A-Z]/.test(value) && /[a-z]/.test(value)) score += 1;
  if (/\d/.test(value)) score += 1;
  if (/[^A-Za-z0-9]/.test(value)) score += 1;
  return Math.min(score, 4);
}

/**
 * Phase 3 (rebuilt — OTP, not a link) — Forgot Password.
 *
 * A single page that walks through all three steps entirely by itself,
 * with no token/identifier ever appearing in the URL:
 *
 *   1. "identifier"  — enter phone or email, request a code.
 *   2. "verify"      — enter the 6-digit code emailed to that address;
 *                      on success the backend hands back a short-lived
 *                      `reset_token` (kept only in this component's
 *                      state, never persisted) that step 3 redeems.
 *   3. "newPassword" — choose + confirm a new password.
 *   4. "success"     — confirmation, then redirect to /login.
 *
 * Replaces the old flow where this page only sent the email and a
 * *separate* page (ResetPasswordPage, reached via an emailed link's
 * token) handled the rest.
 */
export default function ForgotPasswordPage() {
  const navigate = useNavigate();
  const [step, setStep] = useState("identifier");

  const [identifier, setIdentifier] = useState("");
  const [code, setCode] = useState("");
  const [resetToken, setResetToken] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [resendSecondsLeft, setResendSecondsLeft] = useState(0);

  const strength = scorePasswordStrength(newPassword);
  const countdownRef = useRef(null);

  useEffect(() => {
    return () => clearInterval(countdownRef.current);
  }, []);

  function startResendCooldown() {
    setResendSecondsLeft(RESEND_COOLDOWN_SECONDS);
    clearInterval(countdownRef.current);
    countdownRef.current = setInterval(() => {
      setResendSecondsLeft((prev) => {
        if (prev <= 1) {
          clearInterval(countdownRef.current);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
  }

  async function handleRequestCode(event) {
    event?.preventDefault();
    setErrorMessage("");
    if (!identifier.trim()) {
      setErrorMessage("Enter your phone number or email.");
      return;
    }
    setIsSubmitting(true);
    try {
      await requestPasswordReset(identifier.trim());
      setCode("");
      setStep("verify");
      startResendCooldown();
    } catch (error) {
      if (error?.response?.status === 429) {
        setErrorMessage("Too many attempts. Please wait a moment before trying again.");
      } else {
        setErrorMessage(getApiErrorMessage(error, "Something went wrong. Please try again."));
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleVerifyCode(event) {
    event.preventDefault();
    setErrorMessage("");
    if (!/^\d{6}$/.test(code.trim())) {
      setErrorMessage("Enter the 6-digit code.");
      return;
    }
    setIsSubmitting(true);
    try {
      const { reset_token: token } = await verifyPasswordResetOtp(identifier.trim(), code.trim());
      setResetToken(token);
      setStep("newPassword");
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, "That code is incorrect or has expired."));
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleSetNewPassword(event) {
    event.preventDefault();
    setErrorMessage("");

    if (newPassword.length < 8) {
      setErrorMessage("Password must be at least 8 characters.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setErrorMessage("Passwords don't match.");
      return;
    }

    setIsSubmitting(true);
    try {
      await confirmPasswordReset(resetToken, newPassword);
      setStep("success");
      setTimeout(() => navigate("/login", { replace: true }), 2500);
    } catch (error) {
      const fieldErrors = getApiFieldErrors(error);
      const passwordErrors = fieldErrors?.new_password;
      const tokenErrors = fieldErrors?.reset_token;
      if (Array.isArray(passwordErrors) && passwordErrors.length > 0) {
        setErrorMessage(passwordErrors.join(" "));
      } else if (Array.isArray(tokenErrors) && tokenErrors.length > 0) {
        // The signed reset_token expired between steps 2 and 3 — send
        // them back to the very start rather than leaving them stuck on
        // a password form that can never succeed.
        setErrorMessage(`${tokenErrors.join(" ")} Please request a new code.`);
        setStep("identifier");
      } else {
        setErrorMessage(getApiErrorMessage(error, "Something went wrong. Please try again."));
      }
    } finally {
      setIsSubmitting(false);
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

            {step === "identifier" && (
              <form className="login-form" onSubmit={handleRequestCode} noValidate>
                <h1 className="login-form__title">Forgot password?</h1>
                <p className="login-form__subtitle">
                  Enter the phone number or email on your account and we'll send a
                  6-digit verification code.
                </p>

                <label className="login-form__label" htmlFor="identifier">
                  Phone number or email
                </label>
                <input
                  id="identifier"
                  name="identifier"
                  type="text"
                  autoComplete="username"
                  placeholder="0300-1234567 or you@example.com"
                  className="login-form__input"
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  required
                  disabled={isSubmitting}
                  autoFocus
                />

                {errorMessage && (
                  <p className="login-form__error" role="alert">
                    {errorMessage}
                  </p>
                )}

                <button type="submit" className="login-form__submit" disabled={isSubmitting}>
                  {isSubmitting ? (
                    <span className="login-form__submit-content">
                      <span className="login-form__spinner" aria-hidden="true" />
                      Sending…
                    </span>
                  ) : (
                    "Send verification code"
                  )}
                </button>

                <p style={{ textAlign: "center", marginTop: "18px" }}>
                  <Link to="/login" className="login-form__link">
                    Back to sign in
                  </Link>
                </p>
              </form>
            )}

            {step === "verify" && (
              <form className="login-form" onSubmit={handleVerifyCode} noValidate>
                <h1 className="login-form__title">Verify your email</h1>
                <p className="login-form__subtitle">
                  We sent a 6-digit verification code to{" "}
                  <strong>{maskIdentifierForDisplay(identifier.trim())}</strong>.
                </p>

                <label className="login-form__label" htmlFor="otp-code">
                  Verification code
                </label>
                <input
                  id="otp-code"
                  name="code"
                  type="text"
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  placeholder="123456"
                  maxLength={6}
                  className="login-form__input login-form__input--mono"
                  value={code}
                  onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
                  required
                  disabled={isSubmitting}
                  autoFocus
                />

                <p style={{ margin: "-8px 0 16px" }}>
                  {resendSecondsLeft > 0 ? (
                    <span style={{ fontSize: "12.5px", color: "var(--text-secondary)" }}>
                      Resend code in {resendSecondsLeft}s
                    </span>
                  ) : (
                    <button
                      type="button"
                      className="login-form__link"
                      style={{ background: "none", border: "none", padding: 0, cursor: "pointer" }}
                      onClick={handleRequestCode}
                      disabled={isSubmitting}
                    >
                      Resend code
                    </button>
                  )}
                </p>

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
                    "Verify code"
                  )}
                </button>

                <p style={{ textAlign: "center", marginTop: "18px" }}>
                  <button
                    type="button"
                    className="login-form__link"
                    style={{ background: "none", border: "none", padding: 0, cursor: "pointer" }}
                    onClick={() => {
                      setStep("identifier");
                      setErrorMessage("");
                    }}
                  >
                    Use a different phone number or email
                  </button>
                </p>
              </form>
            )}

            {step === "newPassword" && (
              <form className="login-form" onSubmit={handleSetNewPassword} noValidate>
                <h1 className="login-form__title">Choose a new password</h1>

                <label className="login-form__label" htmlFor="newPassword">
                  New password
                </label>
                <div className="login-form__password-wrap">
                  <input
                    id="newPassword"
                    name="newPassword"
                    type={showPassword ? "text" : "password"}
                    autoComplete="new-password"
                    placeholder="••••••••"
                    className="login-form__input login-form__input--password"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    required
                    minLength={8}
                    disabled={isSubmitting}
                    autoFocus
                  />
                  <button
                    type="button"
                    className="login-form__toggle-visibility"
                    onClick={() => setShowPassword((prev) => !prev)}
                    disabled={isSubmitting}
                    aria-label={showPassword ? "Hide password" : "Show password"}
                  >
                    {showPassword ? "Hide" : "Show"}
                  </button>
                </div>

                {newPassword && (
                  <div className="login-form__strength" style={{ margin: "-10px 0 16px" }}>
                    <div style={{ display: "flex", gap: "4px", marginBottom: "6px" }}>
                      {[0, 1, 2, 3].map((i) => (
                        <span
                          key={i}
                          style={{
                            flex: 1,
                            height: "4px",
                            borderRadius: "2px",
                            background:
                              i < strength
                                ? ["var(--error)", "var(--warning)", "var(--accent)", "var(--success)"][
                                    strength - 1
                                  ]
                                : "var(--surface-border)",
                          }}
                        />
                      ))}
                    </div>
                    <span style={{ fontSize: "12px", color: "var(--text-secondary)" }}>
                      {STRENGTH_LABELS[strength]}
                    </span>
                  </div>
                )}

                <label className="login-form__label" htmlFor="confirmPassword">
                  Confirm new password
                </label>
                <input
                  id="confirmPassword"
                  name="confirmPassword"
                  type={showPassword ? "text" : "password"}
                  autoComplete="new-password"
                  placeholder="••••••••"
                  className="login-form__input"
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  required
                  disabled={isSubmitting}
                />

                {errorMessage && (
                  <p className="login-form__error" role="alert">
                    {errorMessage}
                  </p>
                )}

                <button type="submit" className="login-form__submit" disabled={isSubmitting}>
                  {isSubmitting ? (
                    <span className="login-form__submit-content">
                      <span className="login-form__spinner" aria-hidden="true" />
                      Updating…
                    </span>
                  ) : (
                    "Reset password"
                  )}
                </button>
              </form>
            )}

            {step === "success" && (
              <div>
                <h2 className="login-card__success-title">Password reset successfully</h2>
                <p className="login-card__success-detail">
                  Redirecting you to sign in…
                </p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
