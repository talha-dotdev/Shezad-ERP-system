import { useState, useEffect } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useAuth } from "../../context/AuthContext.jsx";
import { getApiErrorMessage } from "../../utils/apiError.js";
import useCompanyBranding from "../../hooks/useCompanyBranding.js";
import "./LoginPage.css";
import AuthBrandPanel from "./AuthBrandPanel.jsx";

/** Local Pakistani mobile format check — 11 digits, starting with 0
 * (separators optional), e.g. "03001234567" or "0300-1234567". */
function looksLikePhone(value) {
  return /^0\d{10}$/.test(value.replace(/\D/g, "")) && !value.includes("@");
}

/** A minimal, non-authoritative shape check — real validation of whether
 * the identifier actually matches an account happens entirely
 * server-side (LoginView); this is just enough to give a helpful inline
 * error before submitting. */
function looksLikeEmail(value) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);
}

/** Formats digits-only input as "03XX-XXXXXXX" while typing, without ever
 * fighting the caret by reformatting on every keystroke from scratch —
 * it only ever inserts the separator, never removes digits the person
 * typed. Left alone (returned unchanged) once the person is clearly
 * typing an email address instead. */
function formatIdentifierAsTyped(value) {
  if (value.includes("@") || /[a-zA-Z]/.test(value)) return value;
  const digits = value.replace(/\D/g, "").slice(0, 11);
  if (digits.length <= 4) return digits;
  return `${digits.slice(0, 4)}-${digits.slice(4)}`;
}

/**
 * Phase 2: Login page improvements — on top of the working Phase 1 auth
 * flow (AuthContext), this adds: show/hide password, Remember me, a
 * Forgot password link, client-side validation with inline field errors,
 * a Caps Lock warning, phone-number formatting as you type, and a
 * friendlier loading/error presentation. No markup class names that
 * already existed were renamed, so the existing CSS still applies;
 * additions live alongside it in LoginPage.css.
 *
 * Security update — one unified field now accepts EITHER the account's
 * phone number OR its email address (see LoginView on the backend,
 * which resolves either to the matching account); there is no separate
 * "log in with email" page or toggle, per the SECURITY doc's "Keep one
 * unified login field" requirement.
 */
export default function LoginPage() {
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);
  const [capsLockOn, setCapsLockOn] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");

  const { login, sessionMessage, clearSessionMessage } = useAuth();
  const navigate = useNavigate();
  const { logo_url: logoUrl } = useCompanyBranding();
  const [logoFailed, setLogoFailed] = useState(false);

  // A session-expired redirect (Phase 1) surfaces its message here once,
  // then clears itself so it doesn't linger after the person deals with it.
  useEffect(() => {
    if (sessionMessage) {
      setErrorMessage(sessionMessage);
      clearSessionMessage();
    }
  }, [sessionMessage, clearSessionMessage]);

  function handleIdentifierChange(event) {
    setIdentifier(formatIdentifierAsTyped(event.target.value));
    if (fieldErrors.identifier) setFieldErrors((prev) => ({ ...prev, identifier: undefined }));
  }

  function handlePasswordKeyEvent(event) {
    if (typeof event.getModifierState === "function") {
      setCapsLockOn(event.getModifierState("CapsLock"));
    }
  }

  function validate() {
    const errors = {};
    const trimmed = identifier.trim();
    if (!trimmed) {
      errors.identifier = "Phone number or email is required.";
    } else if (!looksLikePhone(trimmed) && !looksLikeEmail(trimmed)) {
      errors.identifier = "Enter a valid phone number (0300-1234567) or email address.";
    }
    if (!password) {
      errors.password = "Password is required.";
    }
    setFieldErrors(errors);
    return Object.keys(errors).length === 0;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setErrorMessage("");

    if (!validate()) return;

    setIsSubmitting(true);
    try {
      const trimmed = identifier.trim();
      // Phone numbers still travel to the backend as digits-only (the
      // display formatting with the "-" separator is purely cosmetic);
      // an email address is sent exactly as typed.
      const cleanIdentifier = looksLikePhone(trimmed) ? trimmed.replace(/\D/g, "") : trimmed;

      const result = await login(cleanIdentifier, password, rememberMe);
      if (result?.requiresTwoFactor) {
        navigate("/verify-2fa", {
          replace: true,
          state: {
            preAuthToken: result.preAuthToken,
            method: result.method,
            rememberMe: result.rememberMe,
          },
        });
        return;
      }
      navigate("/dashboard", { replace: true });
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
      <div className="login-shell">
        <AuthBrandPanel />

      <div className="login-card">
        <div className="login-card__gauge" aria-hidden="true" />

        <div className="login-card__body">
          <div className="login-card__brand">
            {logoUrl && !logoFailed ? (
              <span className="login-card__brand-mark login-card__brand-mark--logo">
                <img src={logoUrl} alt="Company logo" onError={() => setLogoFailed(true)} />
              </span>
            ) : (
              <span className="login-card__brand-mark">SE</span>
            )}
            <div>
              <p className="login-card__brand-name">Shezad Enterprise</p>
              <p className="login-card__brand-tagline">Iron &amp; Metal Recycling ERP</p>
            </div>
          </div>

          <form className="login-form" onSubmit={handleSubmit} noValidate>
            <h1 className="login-form__title">Sign in</h1>

            <label className="login-form__label" htmlFor="identifier">
              Email or phone number
            </label>
            <input
              id="identifier"
              name="identifier"
              type="text"
              inputMode="text"
              autoComplete="username"
              placeholder="0300-1234567 or you@example.com"
              className={`login-form__input login-form__input--mono${
                fieldErrors.identifier ? " login-form__input--invalid" : ""
              }`}
              value={identifier}
              onChange={handleIdentifierChange}
              aria-invalid={Boolean(fieldErrors.identifier)}
              aria-describedby={fieldErrors.identifier ? "identifier-error" : undefined}
              required
              disabled={isSubmitting}
            />
            {fieldErrors.identifier && (
              <p id="identifier-error" className="login-form__field-error">
                {fieldErrors.identifier}
              </p>
            )}

            <div className="login-form__label-row">
              <label className="login-form__label" htmlFor="password">
                Password
              </label>
              <Link to="/forgot-password" className="login-form__link" tabIndex={isSubmitting ? -1 : 0}>
                Forgot password?
              </Link>
            </div>
            <div className="login-form__password-wrap">
              <input
                id="password"
                name="password"
                type={showPassword ? "text" : "password"}
                autoComplete="current-password"
                placeholder="••••••••"
                className={`login-form__input login-form__input--password${
                  fieldErrors.password ? " login-form__input--invalid" : ""
                }`}
                value={password}
                onChange={(e) => {
                  setPassword(e.target.value);
                  if (fieldErrors.password) setFieldErrors((prev) => ({ ...prev, password: undefined }));
                }}
                onKeyDown={handlePasswordKeyEvent}
                onKeyUp={handlePasswordKeyEvent}
                aria-invalid={Boolean(fieldErrors.password)}
                aria-describedby={fieldErrors.password ? "password-error" : undefined}
                required
                disabled={isSubmitting}
              />
              <button
                type="button"
                className="login-form__toggle-visibility"
                onClick={() => setShowPassword((prev) => !prev)}
                disabled={isSubmitting}
                aria-label={showPassword ? "Hide password" : "Show password"}
                aria-pressed={showPassword}
              >
                {showPassword ? "Hide" : "Show"}
              </button>
            </div>
            {fieldErrors.password && (
              <p id="password-error" className="login-form__field-error">
                {fieldErrors.password}
              </p>
            )}
            {capsLockOn && (
              <p className="login-form__caps-warning" role="status">
                Caps Lock is on
              </p>
            )}

            <label className="login-form__remember">
              <input
                type="checkbox"
                checked={rememberMe}
                onChange={(e) => setRememberMe(e.target.checked)}
                disabled={isSubmitting}
              />
              <span>Remember me on this device</span>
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
                  Signing in…
                </span>
              ) : (
                "Sign in"
              )}
            </button>
          </form>
        </div>
      </div>
      </div>
    </div>
  );
}
