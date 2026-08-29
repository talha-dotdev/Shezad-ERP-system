import { useEffect, useState } from "react";
import { requestOwnerActionOtp, verifyOwnerActionOtp } from "../../api/authService.js";
import { getApiErrorMessage } from "../../utils/apiError.js";
import "./OwnerVerificationDialog.css";

const RESEND_COOLDOWN_SECONDS = 60;

/**
 * Phase 9 — Owner-Verified Sensitive Actions.
 *
 * Shown whenever a sensitive User Management action (delete/disable a
 * user, remove or grant the Owner role) comes back from the backend
 * with an `owner_verification_required` error (see
 * useOwnerVerifiedAction.js, which drives this dialog). Deliberately
 * does NOT let the person read or enter a code that was sent to their
 * own device — the code is emailed to the organization's Owner
 * (apps/accounts/views.py `_resolve_security_owner`), and only the
 * person holding that inbox can complete this step.
 *
 * Two stages, matching the SECURITY doc's "Security Verification
 * Required -> Send Verification Code -> OTP input -> Verify & Continue"
 * flow:
 *   1. Confirm — explains what's about to happen, one button to trigger
 *      OwnerActionRequestView.
 *   2. Code entry — 6-digit input, submits to OwnerActionVerifyView; on
 *      success calls onVerified(owner_verification_token).
 */
export default function OwnerVerificationDialog({ open, action, targetId, label, onVerified, onCancel }) {
  const [stage, setStage] = useState("confirm");
  const [code, setCode] = useState("");
  const [ownerEmailHint, setOwnerEmailHint] = useState("");
  const [isSending, setIsSending] = useState(false);
  const [isVerifying, setIsVerifying] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [resendSecondsLeft, setResendSecondsLeft] = useState(0);

  useEffect(() => {
    if (!open) return;
    setStage("confirm");
    setCode("");
    setErrorMessage("");
    setOwnerEmailHint("");
    setResendSecondsLeft(0);
  }, [open, action, targetId]);

  useEffect(() => {
    if (resendSecondsLeft <= 0) return undefined;
    const timer = setTimeout(() => setResendSecondsLeft((s) => s - 1), 1000);
    return () => clearTimeout(timer);
  }, [resendSecondsLeft]);

  if (!open) return null;

  async function handleSendCode() {
    setIsSending(true);
    setErrorMessage("");
    try {
      const data = await requestOwnerActionOtp(action, targetId);
      setOwnerEmailHint(data.owner_email_hint || "");
      setStage("code");
      setResendSecondsLeft(RESEND_COOLDOWN_SECONDS);
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, "Couldn't send a verification code. Please try again."));
    } finally {
      setIsSending(false);
    }
  }

  async function handleVerify(event) {
    event.preventDefault();
    setErrorMessage("");
    if (!/^\d{6}$/.test(code.trim())) {
      setErrorMessage("Enter the 6-digit code.");
      return;
    }
    setIsVerifying(true);
    try {
      const data = await verifyOwnerActionOtp(action, targetId, code.trim());
      onVerified(data.owner_verification_token);
    } catch (error) {
      setErrorMessage(getApiErrorMessage(error, "That code is incorrect or has expired."));
    } finally {
      setIsVerifying(false);
    }
  }

  return (
    <div className="owner-verify-dialog__overlay" role="presentation">
      <div
        className="owner-verify-dialog"
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="owner-verify-dialog-title"
      >
        <div className="owner-verify-dialog__icon" aria-hidden="true">
          🛡️
        </div>
        <h2 id="owner-verify-dialog-title" className="owner-verify-dialog__title">
          Security verification required
        </h2>

        {stage === "confirm" && (
          <>
            <p className="owner-verify-dialog__message">
              {label ? `You are about to ${label}.` : "You are about to perform a sensitive action."}{" "}
              A verification code will be sent to the account Owner's registered email —
              not to you — and must be entered here before this can continue.
            </p>

            {errorMessage && (
              <p className="owner-verify-dialog__error" role="alert">
                {errorMessage}
              </p>
            )}

            <div className="owner-verify-dialog__actions">
              <button
                type="button"
                className="owner-verify-dialog__button owner-verify-dialog__button--ghost"
                onClick={onCancel}
                disabled={isSending}
              >
                Cancel
              </button>
              <button
                type="button"
                className="owner-verify-dialog__button owner-verify-dialog__button--primary"
                onClick={handleSendCode}
                disabled={isSending}
              >
                {isSending ? "Sending…" : "Send verification code"}
              </button>
            </div>
          </>
        )}

        {stage === "code" && (
          <form onSubmit={handleVerify} noValidate>
            <p className="owner-verify-dialog__message">
              A verification code has been sent to the account Owner
              {ownerEmailHint ? <> (<strong>{ownerEmailHint}</strong>)</> : null}. Enter it below
              once they've shared it with you.
            </p>

            <label className="owner-verify-dialog__label" htmlFor="owner-otp-code">
              Verification code
            </label>
            <input
              id="owner-otp-code"
              type="text"
              inputMode="numeric"
              autoComplete="one-time-code"
              placeholder="123456"
              maxLength={6}
              className="owner-verify-dialog__input"
              value={code}
              onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
              autoFocus
              disabled={isVerifying}
            />

            <p className="owner-verify-dialog__resend-row">
              {resendSecondsLeft > 0 ? (
                <span>Resend code in {resendSecondsLeft}s</span>
              ) : (
                <button
                  type="button"
                  className="owner-verify-dialog__resend"
                  onClick={handleSendCode}
                  disabled={isSending}
                >
                  {isSending ? "Sending…" : "Resend code"}
                </button>
              )}
            </p>

            {errorMessage && (
              <p className="owner-verify-dialog__error" role="alert">
                {errorMessage}
              </p>
            )}

            <div className="owner-verify-dialog__actions">
              <button
                type="button"
                className="owner-verify-dialog__button owner-verify-dialog__button--ghost"
                onClick={onCancel}
                disabled={isVerifying}
              >
                Cancel
              </button>
              <button
                type="submit"
                className="owner-verify-dialog__button owner-verify-dialog__button--primary"
                disabled={isVerifying}
              >
                {isVerifying ? "Verifying…" : "Verify & continue"}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
