import useStepUpGuard from "../../hooks/useStepUpGuard.js";
import ReAuthDialog from "./ReAuthDialog.jsx";

/**
 * Phase 5 — wraps a sensitive route's content. Renders the dialog (and
 * nothing else) until the person re-verifies for `scope`; renders
 * `children` once a valid step-up token exists. Cancelling sends the
 * person back with `onCancelNavigate` (typically "go to the dashboard")
 * rather than leaving them stuck on a blank page.
 */
export default function StepUpGuard({ scope, label, onCancelNavigate, children }) {
  const { isVerified, markVerified } = useStepUpGuard(scope);

  if (!isVerified) {
    return (
      <ReAuthDialog
        open
        scope={scope}
        label={label}
        onVerified={markVerified}
        onCancel={onCancelNavigate}
      />
    );
  }

  return children;
}
