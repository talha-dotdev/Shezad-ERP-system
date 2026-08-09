import { useCallback, useState } from "react";
import { getStepUpToken } from "../api/tokenStorage.js";

/**
 * Phase 5 — Re-authentication guard. `isVerified` reflects whether a
 * still-valid step-up token already exists for `scope` (see
 * tokenStorage.setStepUpToken, written by reauthService.verify()); if
 * not, the caller should render <ReAuthDialog> and call `markVerified`
 * from its onVerified callback once the person completes it.
 *
 * Deliberately does not re-check on every render — sessionStorage is
 * read once on mount/scope-change, and `markVerified` flips local state
 * directly after a successful verify rather than re-reading storage, so
 * the guarded page doesn't flicker between checks.
 */
export default function useStepUpGuard(scope) {
  const [isVerified, setIsVerified] = useState(() => Boolean(getStepUpToken(scope)));

  const markVerified = useCallback(() => setIsVerified(true), []);
  const recheck = useCallback(() => setIsVerified(Boolean(getStepUpToken(scope))), [scope]);

  return { isVerified, markVerified, recheck };
}
