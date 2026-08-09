import axiosClient from "./axiosClient.js";

/**
 * Phase 7 — Session Management. Talks to
 * apps.accounts.views.SessionListView / SessionRevokeView /
 * SessionRevokeAllView. See those docstrings for the exact shapes.
 */

/** GET /v1/auth/sessions/ — active sessions/devices for the signed-in
 * user, most-recently-active first. */
export async function listSessions() {
  const response = await axiosClient.get("/v1/auth/sessions/");
  return response.data;
}

/** DELETE /v1/auth/sessions/<id>/ — "Log out" one device. */
export async function revokeSession(sessionId) {
  const response = await axiosClient.delete(`/v1/auth/sessions/${sessionId}/`);
  return response.data;
}

/**
 * POST /v1/auth/sessions/logout-all/ — "Log out all other devices" by
 * default (`exceptCurrent: true`, the safe default — see backend
 * docstring for why revoking the very session making this request would
 * be self-defeating). Pass `exceptCurrent: false` only for a deliberate
 * "sign me out everywhere, including this device" action.
 */
export async function revokeAllSessions(exceptCurrent = true) {
  const response = await axiosClient.post("/v1/auth/sessions/logout-all/", {
    except_current: exceptCurrent,
  });
  return response.data;
}
