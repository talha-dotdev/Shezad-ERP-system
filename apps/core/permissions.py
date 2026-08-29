from rest_framework.permissions import BasePermission, SAFE_METHODS

SETTINGS_PERMISSION_CODE = "security.owner_settings"


class IsSameOrganization(BasePermission):
    """
    Object-level guard that enforces the multi-tenancy boundary described in
    the Database Architecture document (Section 3.1): no user may read or
    write a row belonging to an organization other than their own, even if
    they somehow guess/construct a valid UUID for it.

    This is intended as a second, application-layer safety net. The
    Database Architecture document also recommends PostgreSQL row-level
    security policies as a database-layer enforcement of the same rule —
    that is a deployment/migration concern outside the scope of this file.
    """

    message = "You do not have access to this organization's data."

    def has_object_permission(self, request, view, obj):
        user_org_id = getattr(request.user, "organization_id", None)
        obj_org_id = getattr(obj, "organization_id", None)
        if obj_org_id is None:
            # Global/non-org-scoped objects (e.g. lookup tables) are allowed
            # through this particular check.
            return True
        return user_org_id is not None and user_org_id == obj_org_id


class HasPermissionCode(BasePermission):
    """
    Generic DRF permission class that checks the acting user's Role/
    Permission assignments (apps.accounts) for a specific permission code,
    e.g. "purchase.create" or "ledger.adjust".

    Per Database Architecture Section 3.4: authorization must be checked via
    permission-code membership, never via hardcoded role-name checks, so
    that a future multi-tenant product can offer per-business custom roles
    without any code changes here.

    Usage on a view:
        permission_classes = [HasPermissionCode]
        required_permission_code = "purchase.create"
    """

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS and getattr(
            view, "allow_read_without_permission_code", False
        ):
            return True

        required_code = getattr(view, "required_permission_code", None)
        if not required_code:
            # No specific permission code declared on the view — fall back
            # to "must be authenticated" only. Views that need finer-grained
            # control must set `required_permission_code`.
            return bool(request.user and request.user.is_authenticated)

        user = request.user
        if not (user and user.is_authenticated):
            return False
        if getattr(user, "is_superuser", False):
            return True

        return user.has_permission_code(required_code)


class IsOwnerSettingsOrReadOnly(BasePermission):
    """
    Settings module (Phase 1) — used on OrganizationViewSet so that:

      - Any authenticated user in the organization can still READ the
        Organization row (name/logo/etc. are shown in normal UI chrome,
        not just the Settings page), matching the previous behavior.
      - Only users holding "security.owner_settings" (Owner by default —
        see apps.accounts.roles.DEFAULT_ROLE_PERMISSIONS) may UPDATE it.

    Deliberately does NOT grant create/delete — Organization rows are
    still provisioned by signup/admin tooling, never through this API,
    exactly as before this change (previously enforced by restricting the
    whole ViewSet to superusers; this narrows that restriction to write
    methods only, rather than removing it).
    """

    message = "Only an Owner (security.owner_settings) can modify Settings."

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        if request.method not in ("PUT", "PATCH"):
            # POST/DELETE on Organization stay off-limits through this
            # endpoint regardless of permission code — unchanged from the
            # previous "superusers only" behavior for create/delete.
            return bool(getattr(request.user, "is_superuser", False))
        if getattr(request.user, "is_superuser", False):
            return True
        return request.user.has_permission_code(SETTINGS_PERMISSION_CODE)
