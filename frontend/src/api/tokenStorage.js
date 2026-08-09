/**
 * Storage wrapper for JWT tokens + user info, now "Remember me"-aware
 * (Phase 2): checking "Remember me" at login persists the session in
 * localStorage (survives closing the browser); leaving it unchecked uses
 * sessionStorage instead (cleared when the tab/browser closes). The
 * REMEMBER_FLAG_KEY itself always lives in localStorage — it has to be
 * readable before we know which storage the tokens are actually in.
 *
 * All reads/writes go through getStorage()/get()/set() so callers
 * (axiosClient, authService, AuthContext) don't need to know which
 * underlying storage is in play.
 */

const ACCESS_TOKEN_KEY = "shezad_erp_access_token";
const REFRESH_TOKEN_KEY = "shezad_erp_refresh_token";
const USER_KEY = "shezad_erp_user";
const REMEMBER_FLAG_KEY = "shezad_erp_remember_me";
// Phase 4 — "remember this device" so future logins on it can skip the
// 2FA challenge. Always in localStorage (independent of Remember Me):
// it identifies the *browser*, not the session.
const DEVICE_TOKEN_KEY = "shezad_erp_device_token";
// Phase 5 — step-up (re-authentication) tokens, one per protected scope
// ("customers", "khata", ...). Kept in sessionStorage only — a step-up
// verification should not silently survive a full browser restart.
const STEP_UP_PREFIX = "shezad_erp_stepup_";

function isRemembered() {
  return localStorage.getItem(REMEMBER_FLAG_KEY) === "1";
}

function getStorage() {
  return isRemembered() ? localStorage : sessionStorage;
}

/** Reads a key from whichever storage currently holds the session, so a
 * stale value left behind in the other storage (e.g. after switching
 * "Remember me" between logins) is never accidentally picked up. */
function readFromEitherStorage(key) {
  return getStorage().getItem(key) ?? (getStorage() === localStorage ? sessionStorage : localStorage).getItem(key);
}

function clearBothStorages(key) {
  localStorage.removeItem(key);
  sessionStorage.removeItem(key);
}

export function setTokens({ access, refresh }, rememberMe) {
  if (typeof rememberMe === "boolean") {
    localStorage.setItem(REMEMBER_FLAG_KEY, rememberMe ? "1" : "0");
  }
  const storage = getStorage();
  // Writing a fresh session always clears the *other* storage first, so a
  // leftover token from a previous "remember me" choice can't linger.
  const other = storage === localStorage ? sessionStorage : localStorage;
  other.removeItem(ACCESS_TOKEN_KEY);
  other.removeItem(REFRESH_TOKEN_KEY);

  if (access) storage.setItem(ACCESS_TOKEN_KEY, access);
  if (refresh) storage.setItem(REFRESH_TOKEN_KEY, refresh);
}

/** Used after a token-refresh round trip: rotate the stored tokens in
 * place, in whichever storage the session already lives in. */
export function updateTokensAfterRefresh({ access, refresh }) {
  const storage = getStorage();
  if (access) storage.setItem(ACCESS_TOKEN_KEY, access);
  if (refresh) storage.setItem(REFRESH_TOKEN_KEY, refresh);
}

export function getAccessToken() {
  return readFromEitherStorage(ACCESS_TOKEN_KEY);
}

export function getRefreshToken() {
  return readFromEitherStorage(REFRESH_TOKEN_KEY);
}

export function clearTokens() {
  clearBothStorages(ACCESS_TOKEN_KEY);
  clearBothStorages(REFRESH_TOKEN_KEY);
}

export function setUser(user) {
  if (user) getStorage().setItem(USER_KEY, JSON.stringify(user));
}

export function getUser() {
  const raw = readFromEitherStorage(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

export function clearUser() {
  clearBothStorages(USER_KEY);
}

export function clearSession() {
  clearTokens();
  clearUser();
  localStorage.removeItem(REMEMBER_FLAG_KEY);
  // Step-up verifications don't carry over to whoever signs in next on
  // this tab, so they're wiped alongside the rest of the session.
  // (Deliberately NOT clearing DEVICE_TOKEN_KEY here — "remember this
  // device" is meant to survive a normal logout/login cycle for the same
  // person; TwoFactorSettingsPage's "forget this device" is the explicit
  // way to clear it instead.)
  Object.keys(sessionStorage)
    .filter((key) => key.startsWith(STEP_UP_PREFIX))
    .forEach((key) => sessionStorage.removeItem(key));
}

// --- Phase 4: trusted device token -----------------------------------------

export function getDeviceToken() {
  return localStorage.getItem(DEVICE_TOKEN_KEY);
}

export function setDeviceToken(token) {
  if (token) localStorage.setItem(DEVICE_TOKEN_KEY, token);
}

export function clearDeviceToken() {
  localStorage.removeItem(DEVICE_TOKEN_KEY);
}

// --- Phase 5: step-up (re-authentication) tokens ----------------------------

/** Stores a step-up token for `scope`, alongside its own absolute expiry
 * so a stale token left in sessionStorage is never treated as valid. */
export function setStepUpToken(scope, token, expiresInSeconds) {
  const record = { token, expiresAt: Date.now() + expiresInSeconds * 1000 };
  sessionStorage.setItem(STEP_UP_PREFIX + scope, JSON.stringify(record));
}

/** Returns the still-valid token for `scope`, or null if missing/expired
 * (and cleans up the expired entry as a side effect). */
export function getStepUpToken(scope) {
  const raw = sessionStorage.getItem(STEP_UP_PREFIX + scope);
  if (!raw) return null;
  try {
    const { token, expiresAt } = JSON.parse(raw);
    if (Date.now() >= expiresAt) {
      sessionStorage.removeItem(STEP_UP_PREFIX + scope);
      return null;
    }
    return token;
  } catch {
    return null;
  }
}

export function getStepUpExpiry(scope) {
  const raw = sessionStorage.getItem(STEP_UP_PREFIX + scope);
  if (!raw) return null;
  try {
    return JSON.parse(raw).expiresAt;
  } catch {
    return null;
  }
}

export function clearStepUpToken(scope) {
  sessionStorage.removeItem(STEP_UP_PREFIX + scope);
}

/**
 * Decodes a JWT's payload (no signature verification — that's the
 * server's job; this is purely so the client can pre-emptively know
 * "this access token is about to expire" without waiting for a 401).
 * Returns null for anything that doesn't parse as a JWT.
 */
export function decodeJwtPayload(token) {
  if (!token) return null;
  const parts = token.split(".");
  if (parts.length !== 3) return null;
  try {
    const base64 = parts[1].replace(/-/g, "+").replace(/_/g, "/");
    const padded = base64.padEnd(base64.length + ((4 - (base64.length % 4)) % 4), "=");
    return JSON.parse(atob(padded));
  } catch {
    return null;
  }
}

/** True if the token is missing, unparseable, or expires within
 * `skewSeconds` (default 10s, to absorb request latency). */
export function isTokenExpired(token, skewSeconds = 10) {
  const payload = decodeJwtPayload(token);
  if (!payload?.exp) return true;
  return payload.exp * 1000 - skewSeconds * 1000 <= Date.now();
}
