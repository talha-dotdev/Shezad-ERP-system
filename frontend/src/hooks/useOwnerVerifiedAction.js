import { useCallback, useRef, useState } from "react";

/**
 * Phase 9 — Owner-Verified Sensitive Actions.
 *
 * Wraps a single "perform this sensitive action" call so the Owner-OTP
 * challenge (apps.accounts.permissions.require_owner_verification on the
 * backend) is handled transparently: `run()` first attempts the action
 * with no verification header at all; if the backend responds with the
 * distinctive `owner_verification_required` error code (see
 * apps.accounts.permissions.OwnerVerificationRequired), it surfaces
 * `pending` so the caller can render <OwnerVerificationDialog> — once
 * that dialog reports a verified `owner_verification_token`, the exact
 * same action is retried, this time with
 * `X-Owner-Verification-Token` attached, and *that* result (or error) is
 * what `run()`'s original promise resolves/rejects with.
 *
 * `performFn` is always called with a single `config` argument shaped
 * like an axios request config override (e.g. `{ headers: {...} }` or
 * `{}`), so it should look like:
 *   (config) => usersService.deleteUser(id, config)
 *
 * `targetId` and `label` may each be left falsy/omitted when the caller
 * can't compute them itself (e.g. a below-cost sale — the frontend
 * doesn't independently know the current inventory average cost): in
 * that case they're read out of the backend's own 403 response instead
 * (error.details.target_id, set via the `context` argument to
 * apps.accounts.permissions.require_owner_verification server-side).
 * `label` may also be passed as a function `(details) => string` to
 * build a human-readable label from those same backend-supplied
 * details once they arrive, rather than needing them upfront.
 */
export default function useOwnerVerifiedAction() {
  const [pending, setPending] = useState(null); // { action, targetId, label, details } — display-only
  const pendingRef = useRef(null); // { ...same, performFn, resolve, reject } — the real state

  const run = useCallback((action, targetId, label, performFn) => {
    return new Promise((resolve, reject) => {
      (async () => {
        try {
          const result = await performFn({});
          resolve(result);
        } catch (error) {
          const code = error?.response?.data?.error?.code;
          if (error?.response?.status === 403 && code === "owner_verification_required") {
            const details = error?.response?.data?.error?.details || {};
            const resolvedTargetId = targetId || details.target_id || "";
            const resolvedLabel = typeof label === "function" ? label(details) : label;
            pendingRef.current = {
              action,
              targetId: resolvedTargetId,
              label: resolvedLabel,
              details,
              performFn,
              resolve,
              reject,
            };
            setPending({ action, targetId: resolvedTargetId, label: resolvedLabel, details });
          } else {
            reject(error);
          }
        }
      })();
    });
  }, []);

  const cancel = useCallback(() => {
    pendingRef.current?.reject(new Error("Verification cancelled."));
    pendingRef.current = null;
    setPending(null);
  }, []);

  const handleVerified = useCallback(async (ownerVerificationToken) => {
    const current = pendingRef.current;
    if (!current) return;
    try {
      const result = await current.performFn({
        headers: { "X-Owner-Verification-Token": ownerVerificationToken },
      });
      current.resolve(result);
    } catch (error) {
      current.reject(error);
    } finally {
      pendingRef.current = null;
      setPending(null);
    }
  }, []);

  return { pending, run, cancel, handleVerified };
}
