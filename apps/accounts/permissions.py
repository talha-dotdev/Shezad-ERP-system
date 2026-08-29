from django.conf import settings
from django.core import signing
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission

STEP_UP_TOKEN_SALT = "shezad-erp.step-up-verification"
STEP_UP_HEADER = "HTTP_X_STEP_UP_TOKEN"

OWNER_ACTION_TOKEN_SALT = "shezad-erp.owner-action-verification"
OWNER_ACTION_HEADER = "HTTP_X_OWNER_VERIFICATION_TOKEN"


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


class OwnerVerificationRequired(PermissionDenied):
    """
    Phase 9 — raised by require_owner_verification()/
    RequiresOwnerVerification when a sensitive action is attempted
    without a valid Owner-OTP verification token. A distinct
    `default_code` ("owner_verification_required") lets the frontend
    tell this apart from an ordinary 403 (see apps.core.exceptions.
    custom_exception_handler, which surfaces `default_code` as
    `error.code`) and show the security-verification dialog instead of a
    plain "not allowed" message.

    `action`/`target_id`/`context` are optional and, when given, are
    surfaced in the response's `error.details` (see
    apps.core.exceptions.custom_exception_handler) as
    {"action", "target_id", **context}. This exists for cases like a
    below-cost sale (apps/sales/views.py, SalesOrderViewSet.confirm)
    where the frontend can't independently recompute target_id itself
    (it doesn't know the current inventory average cost) — the backend
    hands it back the exact target_id (and human-readable context, e.g.
    which items/prices triggered it) it already computed, so the
    frontend only ever has to request/verify a code, never re-derive
    the binding string. Call sites that omit these (the majority — user
    deletion, opening stock, ...) are unaffected: `details` stays null
    exactly as before, and those frontends build target_id themselves
    from data they already have on hand.
    """

    default_code = "owner_verification_required"
    default_detail = (
        "This action requires a verification code sent to the account Owner."
    )

    def __init__(self, detail=None, action=None, target_id=None, context=None):
        super().__init__(detail)
        if action is not None or target_id is not None or context:
            self.extra_details = {
                "action": action,
                "target_id": target_id,
                **(context or {}),
            }


def issue_owner_action_token(user, action_code, target_id):
    """Signed, stateless proof that `user` already completed Owner-OTP
    verification for exactly this (action, target) — see
    OwnerActionVerifyView (views.py) for where this is issued and
    require_owner_verification (below) for where it's checked."""
    return signing.dumps(
        {"user_id": str(user.id), "action": action_code, "target_id": str(target_id or "")},
        salt=OWNER_ACTION_TOKEN_SALT,
    )


def read_owner_action_token(raw_token, max_age_seconds):
    if not raw_token:
        return None
    try:
        return signing.loads(raw_token, salt=OWNER_ACTION_TOKEN_SALT, max_age=max_age_seconds)
    except signing.BadSignature:
        return None


def require_owner_verification(request, action_code, target_id="", context=None):
    """
    Phase 9 — call this directly from a view (perform_destroy,
    perform_update, a custom action, ...) at the exact point a sensitive
    operation is about to be carried out. Raises OwnerVerificationRequired
    unless the request carries a valid, unexpired
    `X-Owner-Verification-Token` header proving this exact
    (user, action, target) combination already passed Owner-OTP
    verification (POST /v1/auth/owner-otp/verify/).

    Used directly (rather than only via the RequiresOwnerVerification
    permission class below) for cases where whether verification is even
    required depends on the request body — e.g. UserViewSet only needs
    this when a PATCH is actually toggling `is_active` off, not for every
    ordinary profile edit.

    `context` (optional) is passed straight through to
    OwnerVerificationRequired — see its docstring — for call sites where
    the frontend needs the backend to hand back target_id/details rather
    than recompute them itself.
    """
    ttl_minutes = getattr(settings, "OWNER_ACTION_TOKEN_TTL_MINUTES", 10)
    raw_token = request.META.get(OWNER_ACTION_HEADER, "")
    payload = read_owner_action_token(raw_token, max_age_seconds=ttl_minutes * 60)
    user = request.user
    valid = (
        payload is not None
        and payload.get("user_id") == str(user.id)
        and payload.get("action") == action_code
        and payload.get("target_id") == str(target_id or "")
    )
    if not valid:
        raise OwnerVerificationRequired(action=action_code, target_id=target_id, context=context)


class RequiresOwnerVerification(BasePermission):
    """
    Phase 9 — object-level Owner-OTP guard for endpoints where the
    sensitive action always applies to a single model instance (e.g.
    destroying one record). Pair with a view attribute
    `owner_action_code` set to one of apps.accounts.sensitive_actions'
    registered codes; the object's `id` is used as the target.

    Views where whether Owner-OTP is required depends on the request
    body (not just which object/action) should call
    require_owner_verification() directly instead — see
    UserViewSet.perform_update.
    """

    def has_object_permission(self, request, view, obj):
        action_code = getattr(view, "owner_action_code", None)
        if not action_code:
            return True
        require_owner_verification(request, action_code, getattr(obj, "id", ""))
        return True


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
