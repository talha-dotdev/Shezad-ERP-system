import { useState, useEffect } from "react";
import { useNavigate, Link } from "react-router-dom";
import { useAuth } from "../../context/AuthContext.jsx";
import { getApiErrorMessage } from "../../utils/apiError.js";
import "./LoginPage.css";

/** Formats digits-only input as "03XX-XXXXXXX" while typing, without ever
 * fighting the caret by reformatting on every keystroke from scratch —
 * it only ever inserts the separator, never removes digits the person typed. */
function formatPhoneAsTyped(value) {
  const digits = value.replace(/\D/g, "").slice(0, 11);
  if (digits.length <= 4) return digits;
  return `${digits.slice(0, 4)}-${digits.slice(4)}`;
}

/** Local Pakistani mobile format: 03XX-XXXXXXX (11 digits, starts with 0). */
function isValidPhone(value) {
  return /^0\d{3}-?\d{7}$/.test(value);
}

/**
 * Phase 2: Login page improvements — on top of the working Phase 1 auth
 * flow (AuthContext), this adds: show/hide password, Remember me, a
 * Forgot password link, client-side validation with inline field errors,
 * a Caps Lock warning, phone-number formatting as you type, and a
 * friendlier loading/error presentation. No markup class names that
 * already existed were renamed, so the existing CSS still applies;
 * additions live alongside it in LoginPage.css.
 */
export default function LoginPage() {
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(false);
  const [capsLockOn, setCapsLockOn] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");

  const { login, sessionMessage, clearSessionMessage } = useAuth();
  const navigate = useNavigate();

  // A session-expired redirect (Phase 1) surfaces its message here once,
  // then clears itself so it doesn't linger after the person deals with it.
  useEffect(() => {
    if (sessionMessage) {
      setErrorMessage(sessionMessage);
      clearSessionMessage();
    }
  }, [sessionMessage, clearSessionMessage]);

  function handlePhoneChange(event) {
    setPhone(formatPhoneAsTyped(event.target.value));
    if (fieldErrors.phone) setFieldErrors((prev) => ({ ...prev, phone: undefined }));
  }

  function handlePasswordKeyEvent(event) {
    if (typeof event.getModifierState === "function") {
      setCapsLockOn(event.getModifierState("CapsLock"));
    }
  }

  function validate() {
    const errors = {};
    if (!phone.trim()) {
      errors.phone = "Phone number is required.";
    } else if (!isValidPhone(phone.trim())) {
      errors.phone = "Enter an 11-digit phone number, e.g. 0300-1234567.";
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
     const cleanPhone = phone.replace(/\D/g, "");

const result = await login(cleanPhone, password, rememberMe);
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
            <h1 className="login-form__title">Sign in</h1>

            <label className="login-form__label" htmlFor="phone">
              Phone number
            </label>
            <input
              id="phone"
              name="phone"
              type="tel"
              inputMode="tel"
              autoComplete="tel"
              placeholder="0300-1234567"
              className={`login-form__input login-form__input--mono${
                fieldErrors.phone ? " login-form__input--invalid" : ""
              }`}
              value={phone}
              onChange={handlePhoneChange}
              aria-invalid={Boolean(fieldErrors.phone)}
              aria-describedby={fieldErrors.phone ? "phone-error" : undefined}
              required
              disabled={isSubmitting}
            />
            {fieldErrors.phone && (
              <p id="phone-error" className="login-form__field-error">
                {fieldErrors.phone}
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
  );
}
