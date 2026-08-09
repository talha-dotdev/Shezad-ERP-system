/**
 * Tiny pub/sub so axiosClient (which has no React context) can tell
 * AuthContext "the session just ended" without importing React state
 * directly — that would create a circular dependency (AuthContext ->
 * authService -> axiosClient -> AuthContext). A plain EventTarget is all
 * this needs; no extra dependency required.
 */
const target = new EventTarget();

export const AUTH_EVENTS = {
  // Fired when a refresh attempt fails (refresh token missing, expired,
  // or already blacklisted) — the session is over and the person needs
  // to sign in again.
  SESSION_EXPIRED: "shezad-erp:session-expired",
};

export function emitAuthEvent(type, detail) {
  target.dispatchEvent(new CustomEvent(type, { detail }));
}

/** Returns an unsubscribe function, so callers can clean up in useEffect. */
export function onAuthEvent(type, handler) {
  target.addEventListener(type, handler);
  return () => target.removeEventListener(type, handler);
}
