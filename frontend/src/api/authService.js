import axiosClient from "./axiosClient.js";
import {
  setTokens,
  setUser,
  clearSession,
  getRefreshToken,
  getDeviceToken,
  setDeviceToken,
} from "./tokenStorage.js";

/**
 * Calls POST /accounts/login/ (Phase 1 / Batch 1) with {phone, password}.
 * Phase 4 adds a possible second outcome: if the account has 2FA
 * enabled and this browser isn't a recognized trusted device (see
 * getDeviceToken below), the backend responds with
 * {requires_2fa: true, pre_auth_token, method} instead of tokens — this
 * function returns that shape as-is (with `requiresTwoFactor: true`
 * added) rather than throwing, so AuthContext.login() can redirect to
 * the verification step instead of treating it as a failure.
 *
 * On an immediate success (no 2FA, or a trusted device), persists the
 * returned access/refresh tokens AND the user object (Phase 2 adds
 * `rememberMe`: true persists the session in localStorage across browser
 * restarts, false keeps it in sessionStorage — see tokenStorage.js), then
 * returns the {access, refresh, user} payload as-is so callers
 * (AuthContext) can update in-memory state without a second round trip.
 *
 * Errors are left to propagate as the axios error object — LoginPage is
 * responsible for reading `error.response.data.error.message`, which is
 * the consistent shape the backend's custom_exception_handler guarantees
 * (see apps/core/exceptions.py) for every failure case: wrong credentials,
 * inactive account, validation errors, or rate-limited (429) attempts.
 */
export async function login(phone, password, rememberMe = false) {
  const response = await axiosClient.post("/v1/auth/login/", {
    phone,
    password,
    device_token: getDeviceToken(),
  });

  if (response.data.requires_2fa) {
    return {
      requiresTwoFactor: true,
      preAuthToken: response.data.pre_auth_token,
      method: response.data.method,
      rememberMe,
    };
  }

  setTokens({ access: response.data.access, refresh: response.data.refresh }, rememberMe);
  setUser(response.data.user);
  return response.data;
}

/**
 * Phase 4 — completes sign-in after a 2FA challenge (see login() above).
 * Persists tokens/user exactly like login() does on a direct success,
 * and additionally remembers the device token (if the person opted to
 * trust this device) so future logins can skip the challenge entirely.
 */
export async function completeTwoFactorLogin(twoFactorResult, rememberMe) {
  if (twoFactorResult.device_token) {
    setDeviceToken(twoFactorResult.device_token);
  }
  setTokens(
    { access: twoFactorResult.access, refresh: twoFactorResult.refresh },
    rememberMe
  );
  setUser(twoFactorResult.user);
  return twoFactorResult;
}

/**
 * Logs out both locally and on the server: blacklists the current refresh
 * token (see apps/accounts/views.py LogoutView) so it can never be
 * replayed to mint a fresh access token, then clears local session state
 * regardless of whether the server call succeeds — a network hiccup
 * during logout should never leave someone stuck "logged in" on a device
 * they were trying to sign out of.
 */
export async function logout() {
  const refresh = getRefreshToken();
  try {
    if (refresh) {
      await axiosClient.post("/v1/auth/logout/", { refresh });
    }
  } catch {
    // Intentionally swallowed — see docstring above. The refresh token
    // may already be expired/blacklisted, which is fine: the end state
    // ("no longer able to authenticate with it") is the same either way.
  } finally {
    clearSession();
  }
}

/**
 * Phase 3 — Forgot Password (request step). Always resolves with the
 * backend's generic confirmation message; never throws for "no such
 * account" since the backend deliberately never reveals that (see
 * ForgotPasswordSerializer docstring) — only real network/validation
 * failures reject.
 */
export async function requestPasswordReset(identifier) {
  const response = await axiosClient.post("/v1/auth/password/reset/", { identifier });
  return response.data;
}

/** Phase 3 — Forgot Password (confirm step): raw token from the emailed
 * link + the chosen new password. */
export async function confirmPasswordReset(token, newPassword) {
  const response = await axiosClient.post("/v1/auth/password/reset/confirm/", {
    token,
    new_password: newPassword,
  });
  return response.data;
}
