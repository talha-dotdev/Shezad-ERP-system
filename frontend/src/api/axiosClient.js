import axios from "axios";
import {
  getAccessToken,
  getRefreshToken,
  updateTokensAfterRefresh,
  clearSession,
} from "./tokenStorage.js";
import { AUTH_EVENTS, emitAuthEvent } from "./authEvents.js";
import { getStepUpToken } from "./tokenStorage.js";

// Phase 5 — maps request URL prefixes to the re-authentication "scope"
// they require (see apps.accounts.permissions.RequiresStepUp on the
// backend, and useStepUpGuard.js / ReAuthDialog.jsx on the frontend).
// Extend this list alongside settings.STEP_UP_PROTECTED_SCOPES as more
// modules (Khata, Reports, Settings, Payroll, Owner Settings) adopt
// re-authentication — no other axiosClient change is needed.
const STEP_UP_SCOPES_BY_PATH = [
  { prefix: "/v1/customers/", scope: "customers" },
  { prefix: "/v1/sales/", scope: "sales" },
  { prefix: "/v1/core/organizations/", scope: "settings" },
  { prefix: "/v1/core/settings-summary/", scope: "settings" },
  // Backup & Recovery reuses the "settings" step-up scope — see
  // apps.core.backup_views.BackupSettingsView/BackupRunView, which set
  // step_up_scope = "settings" the same way OrganizationViewSet does.
  { prefix: "/v1/core/backups/settings/", scope: "settings" },
  { prefix: "/v1/core/backups/run/", scope: "settings" },
  { prefix: "/v1/core/backups/upload/", scope: "settings" },
  { prefix: "/v1/core/restores/", scope: "settings" },
];

function stepUpScopeForUrl(url = "") {
  const match = STEP_UP_SCOPES_BY_PATH.find(({ prefix }) => url.includes(prefix));
  return match?.scope;
}

/**
 * Base axios instance pointed at the Django backend.
 *
 * Phase 1 — full JWT flow:
 *  - Request interceptor: attaches `Authorization: Bearer <token>`.
 *  - Response interceptor: on a 401 from an *authenticated* request,
 *    transparently refreshes the access token (via SimpleJWT's rotating
 *    refresh endpoint) and retries the original request exactly once.
 *  - Concurrent 401s share a single in-flight refresh call (rather than
 *    each firing its own refresh and racing each other) via
 *    `refreshPromise` below.
 *  - Infinite-loop protection: a request is only ever retried once
 *    (`config._retry`), and the refresh call itself is made on a bare
 *    axios instance — not `axiosClient` — so a failing refresh can never
 *    re-trigger this same interceptor.
 *  - If the refresh call itself fails (refresh token missing, expired,
 *    or blacklisted), the session is torn down and a SESSION_EXPIRED
 *    event is emitted for AuthContext to react to with a friendly
 *    "your session has expired" message + redirect to /login.
 */
const baseURL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

const axiosClient = axios.create({
  baseURL,
  headers: {
    "Content-Type": "application/json",
  },
});

// Deliberately a *separate* plain axios instance for the refresh call
// itself — it must never go through axiosClient's own interceptors, or a
// failed refresh could recursively trigger another refresh attempt.
const refreshClient = axios.create({ baseURL });

// Endpoints that should never trigger the refresh flow even on a 401 —
// hitting these gives an auth failure that refreshing a token can't fix.
const AUTH_EXEMPT_PATHS = ["/v1/auth/login/", "/v1/auth/login/refresh/"];

function isAuthExempt(url = "") {
  return AUTH_EXEMPT_PATHS.some((path) => url.includes(path));
}

axiosClient.interceptors.request.use((config) => {
  const token = getAccessToken();
  if (token) {
    config.headers = config.headers || {};
    config.headers.Authorization = `Bearer ${token}`;
  }
  // Phase 5 — silently attach a still-valid step-up token for scopes
  // that need one. If none is present/valid, the request goes through
  // without the header and the backend's RequiresStepUp permission
  // returns 403 with a body the caller can react to (see
  // useStepUpGuard.js, which is what actually prompts for
  // re-authentication before these requests are ever made in practice).
  const scope = stepUpScopeForUrl(config.url);
  if (scope) {
    const stepUpToken = getStepUpToken(scope);
    if (stepUpToken) {
      config.headers = config.headers || {};
      config.headers["X-Step-Up-Token"] = stepUpToken;
    }
  }
  return config;
});

// Shared in-flight refresh promise: the first 401 kicks off a refresh;
// every other request that 401s while that refresh is still pending just
// awaits the same promise instead of firing its own.
let refreshPromise = null;

function refreshAccessToken() {
  if (!refreshPromise) {
    const refresh = getRefreshToken();
    if (!refresh) {
      refreshPromise = Promise.reject(new Error("No refresh token available."));
    } else {
      refreshPromise = refreshClient
        .post("/v1/auth/login/refresh/", { refresh })
        .then(({ data }) => {
          // ROTATE_REFRESH_TOKENS=True on the backend (settings.py) means
          // every refresh call also returns a brand-new refresh token —
          // the old one is blacklisted server-side the moment this
          // response lands, so it's essential we persist the new one too,
          // not just the new access token.
          updateTokensAfterRefresh({ access: data.access, refresh: data.refresh });
          return data.access;
        })
        .finally(() => {
          refreshPromise = null;
        });
    }
  }
  return refreshPromise;
}

axiosClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const { config, response } = error;

    if (!response || response.status !== 401 || !config || config._retry || isAuthExempt(config.url)) {
      return Promise.reject(error);
    }

    config._retry = true;

    try {
      const newAccessToken = await refreshAccessToken();
      config.headers = config.headers || {};
      config.headers.Authorization = `Bearer ${newAccessToken}`;
      return axiosClient(config);
    } catch (refreshError) {
      clearSession();
      emitAuthEvent(AUTH_EVENTS.SESSION_EXPIRED, {
        reason: "Your session has expired. Please sign in again.",
      });
      return Promise.reject(refreshError);
    }
  }
);

export default axiosClient;
