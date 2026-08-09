import axiosClient from "./axiosClient.js";
import { setStepUpToken, clearStepUpToken } from "./tokenStorage.js";

/**
 * Phase 5 — Re-authentication (step-up verification) for sensitive ERP
 * pages. `verify()` persists the returned token via tokenStorage so
 * axiosClient can attach it automatically on subsequent requests to that
 * scope (see axiosClient.js's STEP_UP_SCOPES_BY_PATH) — callers don't
 * need to thread the token through themselves.
 */

export async function getMethods() {
  const response = await axiosClient.get("/v1/auth/reauth/methods/");
  return response.data;
}

export async function sendReauthCode() {
  const response = await axiosClient.post("/v1/auth/reauth/send-code/");
  return response.data;
}

export async function verify({ scope, password, code, backupCode }) {
  const response = await axiosClient.post("/v1/auth/reauth/verify/", {
    scope,
    password,
    code,
    backup_code: backupCode,
  });
  const { step_up_token: token, expires_in_seconds: expiresIn } = response.data;
  setStepUpToken(scope, token, expiresIn);
  return response.data;
}

export function forgetVerification(scope) {
  clearStepUpToken(scope);
}
