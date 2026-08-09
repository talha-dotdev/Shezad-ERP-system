from django.conf import settings
from django.core import signing
from rest_framework.permissions import BasePermission

STEP_UP_TOKEN_SALT = "shezad-erp.step-up-verification"
STEP_UP_HEADER = "HTTP_X_STEP_UP_TOKEN"


def issue_step_up_token(user, scope):
    """Signed, stateless step-up token — see ReAuthVerifyView (views.py)
    for where this is issued and RequiresStepUp (below) for where it's
    checked. Stateless on purpose: no extra table/row per verification,
    just a signed payload the server can re-validate on every request
    without a DB round trip."""
    return signing.dumps({"user_id": str(user.id), "scope": scope}, salt=STEP_UP_TOKEN_SALT)


def read_step_up_token(raw_token, max_age_seconds):
    """Returns the decoded payload dict, or None if missing/invalid/expired."""
    if not raw_token:
        return None
    try:
        return signing.loads(raw_token, salt=STEP_UP_TOKEN_SALT, max_age=max_age_seconds)
    except signing.BadSignature:
        return None


class RequiresStepUp(BasePermission):
    """
    Phase 5 — Re-authentication guard for sensitive ERP pages/endpoints
    (Customers, Khata, Reports, Settings, Payroll, Owner Settings — SRS
    Phase 5). A view sets `step_up_scope = "customers"` (etc.); this
    class then requires a valid, unexpired, scope-matching step-up token
    in the `X-Step-Up-Token` request header, obtained from
    POST /v1/auth/reauth/verify/ (see ReAuthVerifyView).

    Deliberately stacked alongside — not instead of — the view's normal
    permission classes (IsAuthenticated, HasPermissionCode, etc.): being
    re-authenticated does not by itself grant access, it only proves
    "this is really you" for however long the token is valid
    (settings.STEP_UP_VERIFICATION_TTL_MINUTES).
    """

    message = "Please verify your identity again to access this section."
    code = "step_up_required"

    def has_permission(self, request, view):
        scope = getattr(view, "step_up_scope", None)
        if not scope:
            # No scope declared on the view — nothing to enforce here.
            return True
        user = request.user
        if not (user and user.is_authenticated):
            return False

        ttl_minutes = getattr(settings, "STEP_UP_VERIFICATION_TTL_MINUTES", 10)
        raw_token = request.META.get(STEP_UP_HEADER, "")
        payload = read_step_up_token(raw_token, max_age_seconds=ttl_minutes * 60)
        if not payload:
            return False
        return payload.get("user_id") == str(user.id) and payload.get("scope") == scope


class IsOrganizationAdmin(BasePermission):
    """
    Restricts an endpoint to users holding a Role flagged as the
    organization's Owner/Admin role (SRS Section 5) — e.g. user management,
    role/permission assignment. Superusers always pass.

    This checks for the specific "user.manage" permission code rather than
    a hardcoded role name, consistent with the permission-code-based
    authorization model described in Database Architecture Section 3.4.
    """

    message = "Only an organization administrator can perform this action."

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        if user.is_superuser:
            return True
        return user.has_permission_code("user.manage")


class IsSelfOrOrganizationAdmin(BasePermission):
    """Allows a user to manage their own account, or an admin to manage any
    account within the same organization."""

    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.is_superuser:
            return True
        if obj.id == user.id:
            return True
        return (
            obj.organization_id == user.organization_id
            and user.has_permission_code("user.manage")
        )
