import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { confirmPasswordReset } from "../../api/authService.js";
import { getApiErrorMessage, getApiFieldErrors } from "../../utils/apiError.js";
import "./LoginPage.css";
import AuthBrandPanel from "./AuthBrandPanel.jsx";

const STRENGTH_LABELS = ["Very weak", "Weak", "Fair", "Good", "Strong"];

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
 * Phase 3 — Forgot Password (confirm step). Reached via the emailed link
 * at /reset-password/:token. Submits the raw token (never shown/editable
 * — it's entirely from the URL) plus the chosen new password to
 * POST /accounts/password/reset/confirm/.
 */
export default function ResetPasswordPage() {
  const { token } = useParams();
  const navigate = useNavigate();

  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [success, setSuccess] = useState(false);

  const strength = scorePasswordStrength(newPassword);

  async function handleSubmit(event) {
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
      await confirmPasswordReset(token, newPassword);
      setSuccess(true);
      setTimeout(() => navigate("/login", { replace: true }), 2500);
    } catch (error) {
      const fieldErrors = getApiFieldErrors(error);
      const passwordErrors = fieldErrors?.new_password || fieldErrors?.token;
      if (Array.isArray(passwordErrors) && passwordErrors.length > 0) {
        setErrorMessage(passwordErrors.join(" "));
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

          {success ? (
            <div>
              <h2 className="login-card__success-title">Password updated</h2>
              <p className="login-card__success-detail">
                Your password has been reset. Redirecting you to sign in…
              </p>
            </div>
          ) : (
            <form className="login-form" onSubmit={handleSubmit} noValidate>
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
                  "Update password"
                )}
              </button>

              <p style={{ textAlign: "center", marginTop: "18px" }}>
                <Link to="/login" className="login-form__link">
                  Back to sign in
                </Link>
              </p>
            </form>
          )}
        </div>
      </div>
      </div>
    </div>
  );
}
