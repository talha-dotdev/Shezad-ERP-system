import { useState } from "react";
import { Link } from "react-router-dom";
import { requestPasswordReset } from "../../api/authService.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import "./LoginPage.css";

/**
 * Phase 3 — Forgot Password (request step).
 *
 * Reuses LoginPage's visual language (same card/gauge/brand) so this
 * reads as part of the same auth flow rather than a bolted-on page.
 * Submits to POST /accounts/password/reset/, which always responds with
 * the same generic confirmation regardless of whether the identifier
 * matched an account (see backend ForgotPasswordSerializer docstring) —
 * this page shows that confirmation as-is rather than trying to
 * second-guess whether the email was actually sent.
 */
export default function ForgotPasswordPage() {
  const [identifier, setIdentifier] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [submitted, setSubmitted] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setErrorMessage("");

    if (!identifier.trim()) {
      setErrorMessage("Enter your phone number or email to continue.");
      return;
    }

    setIsSubmitting(true);
    try {
      await requestPasswordReset(identifier.trim());
      setSubmitted(true);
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

  return (
    <div className="login-screen">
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

          {submitted ? (
            <div>
              <h2 className="login-card__success-title">Check your email</h2>
              <p className="login-card__success-detail">
                If an account matches that phone number or email, we&apos;ve sent a
                password reset link. It expires in 30 minutes and can only be used
                once. Didn&apos;t get it? Check your spam folder, or{" "}
                <button
                  type="button"
                  className="login-form__link"
                  style={{ background: "none", border: "none", padding: 0, cursor: "pointer" }}
                  onClick={() => setSubmitted(false)}
                >
                  try again
                </button>
                .
              </p>
              <Link to="/login" className="login-form__submit" style={{ display: "block", textAlign: "center", marginTop: "22px", textDecoration: "none" }}>
                Back to sign in
              </Link>
            </div>
          ) : (
            <form className="login-form" onSubmit={handleSubmit} noValidate>
              <h1 className="login-form__title">Reset your password</h1>
              <p className="login-card__success-detail" style={{ margin: "-12px 0 22px" }}>
                Enter the phone number or email on your account and we&apos;ll send
                you a link to reset your password.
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
                    Sending link…
                  </span>
                ) : (
                  "Send reset link"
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
  );
}
