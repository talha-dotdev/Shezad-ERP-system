import axiosClient from "./axiosClient.js";

/**
 * Phase 4 — Two-Factor Authentication.
 *
 * Two distinct groups of calls here:
 *  - Login-time (unauthenticated, identified by `preAuthToken` instead of
 *    a session): verifyLogin, resendLoginOtp.
 *  - Settings-time (authenticated, Settings > Two-Factor): status,
 *    setupApp, sendEnableCode, enable, disable, regenerateBackupCodes,
 *    listTrustedDevices, revokeTrustedDevice.
 */

// --- Login-time (step 2 of sign-in) -----------------------------------------

export async function verifyLogin({
  preAuthToken,
  code,
  backupCode,
  trustDevice = false,
  deviceLabel = "",
}) {
  const response = await axiosClient.post("/v1/auth/2fa/verify/", {
    pre_auth_token: preAuthToken,
    code,
    backup_code: backupCode,
    trust_device: trustDevice,
    device_label: deviceLabel,
  });
  return response.data;
}

export async function resendLoginOtp(preAuthToken) {
  const response = await axiosClient.post("/v1/auth/2fa/resend/", {
    pre_auth_token: preAuthToken,
  });
  return response.data;
}

// --- Settings-time (Settings > Two-Factor) ----------------------------------

export async function getStatus() {
  const response = await axiosClient.get("/v1/auth/2fa/status/");
  return response.data;
}

export async function setupAuthenticatorApp() {
  const response = await axiosClient.post("/v1/auth/2fa/setup/app/");
  return response.data;
}

export async function sendEnableCode() {
  const response = await axiosClient.post("/v1/auth/2fa/setup/send-code/");
  return response.data;
}

export async function enable(method, code) {
  const response = await axiosClient.post("/v1/auth/2fa/enable/", { method, code });
  return response.data;
}

export async function disable(password) {
  const response = await axiosClient.post("/v1/auth/2fa/disable/", { password });
  return response.data;
}

export async function regenerateBackupCodes() {
  const response = await axiosClient.post("/v1/auth/2fa/backup-codes/regenerate/");
  return response.data;
}

export async function listTrustedDevices() {
  const response = await axiosClient.get("/v1/auth/2fa/trusted-devices/");
  return response.data;
}

export async function revokeTrustedDevice(deviceId) {
  const response = await axiosClient.delete("/v1/auth/2fa/trusted-devices/", {
    params: deviceId ? { device_id: deviceId } : undefined,
  });
  return response.data;
}
