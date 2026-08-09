"""
Phase 6 — Role Based Security.

Defines the six SRS Section 5 roles (Owner, Manager, Cashier, Salesman,
Accountant, Auditor) and which permission codes each holds by default, plus
`seed_default_roles(organization)` which actually creates them for a given
Organization. Used from two places so both a fresh install and an org
created later get the same roles with no manual setup:

  - apps/accounts/migrations/0005_seed_default_roles.py — backfills every
    Organization that already exists at migration time.
  - apps/accounts/signals.py — runs automatically the moment a brand new
    Organization is created (post_save signal), so a second tenant added
    down the line (once this becomes multi-tenant, per the Database
    Architecture doc) needs no extra migration step.

Nothing here is exclusive — an Owner/Admin can still add, rename, or
re-permission roles at any time via the existing Role/RolePermission
endpoints (RoleViewSet / RolePermissionViewSet in views.py). This module
only defines sane, SRS-aligned starting points.

Permission codes referenced below that don't exist yet in the global
Permission catalog (e.g. a future Sales/Khata module's codes) are simply
skipped — seed_default_roles() never invents new Permission rows itself,
it only wires up RolePermission links for codes some other migration has
already registered (apps.customers' 0002_seed_permissions, and the
`user.manage` / `role.manage` / `session.*` / `security.*` codes seeded by
this app's own migration below).
"""

OWNER = "Owner"
MANAGER = "Manager"
CASHIER = "Cashier"
SALESMAN = "Salesman"
ACCOUNTANT = "Accountant"
AUDITOR = "Auditor"

# Codes this app itself is responsible for registering in the Permission
# catalog (parallel to how apps.customers registers its own customer.*
# codes in its 0002_seed_permissions migration).
ACCOUNTS_OWNED_PERMISSION_CODES = [
    ("user.manage", "Create, edit, and deactivate user accounts"),
    ("role.manage", "Create roles and assign permissions to them"),
    ("session.manage_own", "View and revoke this user's own active sessions/devices"),
    ("session.manage_others", "View and revoke any user's active sessions/devices (SRS Phase 7)"),
    ("security.audit_log.view", "View the organization's security audit log (SRS Phase 10)"),
    ("security.owner_settings", "Access Owner-only settings and financial/permission changes (SRS Phase 11)"),
    ("security.login_history.view_others", "View other users' login history, not just your own (SRS Phase 8)"),
]

# Every permission code each default role is granted. Referencing a code
# that isn't registered yet (e.g. a not-yet-built module) is harmless —
# seed_default_roles() silently skips codes it can't find, see below.
DEFAULT_ROLE_PERMISSIONS = {
    OWNER: [
        # Owner gets everything currently known, full stop — SRS Phase 11
        # additionally requires Owner-sensitive actions to pass through
        # re-authentication even though the permission itself is granted
        # (see RequiresStepUp / settings.STEP_UP_PROTECTED_SCOPES).
        "user.manage",
        "role.manage",
        "session.manage_own",
        "session.manage_others",
        "security.audit_log.view",
        "security.owner_settings",
        "security.login_history.view_others",
        "customer.view",
        "customer.create",
        "customer.update",
        "customer.delete",
        "supplier.view",
        "supplier.create",
        "supplier.update",
        "supplier.delete",
        "supplier.block",
        "supplier.modify_financials",
        "supplier.verify_document",
    ],
    MANAGER: [
        # Day-to-day operational control, but not user/role administration
        # or Owner-only settings (SRS Section 5 + Phase 11).
        "session.manage_own",
        "security.audit_log.view",
        "security.login_history.view_others",
        "customer.view",
        "customer.create",
        "customer.update",
        "customer.delete",
        "supplier.view",
        "supplier.create",
        "supplier.update",
        "supplier.delete",
        "supplier.block",
        "supplier.modify_financials",
        "supplier.verify_document",
    ],
    CASHIER: [
        "session.manage_own",
        "customer.view",
        "customer.create",
        "supplier.view",
    ],
    SALESMAN: [
        "session.manage_own",
        "customer.view",
        "customer.create",
        "supplier.view",
    ],
    ACCOUNTANT: [
        # Financial visibility (ledger/reports codes will slot in here as
        # those modules are built), but no ability to create/edit the
        # underlying party records.
        "session.manage_own",
        "security.audit_log.view",
        "customer.view",
        "supplier.view",
    ],
    AUDITOR: [
        # Read-only across the board, plus explicit audit-log access —
        # that visibility is the core of the role (SRS Section 5).
        "session.manage_own",
        "security.audit_log.view",
        "customer.view",
        "supplier.view",
    ],
}

SYSTEM_DEFAULT_ROLE_NAMES = list(DEFAULT_ROLE_PERMISSIONS.keys())


def seed_default_roles(organization, role_model=None, permission_model=None, role_permission_model=None):
    """
    Idempotently ensures `organization` has all six SYSTEM_DEFAULT_ROLE_NAMES,
    each wired up to DEFAULT_ROLE_PERMISSIONS, without touching roles the
    Owner has already customized (existing RolePermission rows for a role
    are left as-is if the role already existed — only missing roles/links
    are added).

    The `*_model` params exist so this same function works both from a
    migration (which must use `apps.get_model(...)` historical models, not
    the real model classes) and from the live signal handler (real
    classes). Defaults to importing the real classes when omitted.
    """
    if role_model is None or permission_model is None or role_permission_model is None:
        from .models import Permission as _Permission
        from .models import Role as _Role
        from .models import RolePermission as _RolePermission

        role_model = role_model or _Role
        permission_model = permission_model or _Permission
        role_permission_model = role_permission_model or _RolePermission

    permission_by_code = {p.code: p for p in permission_model.objects.all()}

    for role_name in SYSTEM_DEFAULT_ROLE_NAMES:
        role, _ = role_model.objects.get_or_create(
            organization=organization,
            name=role_name,
            defaults={"is_system_default": True},
        )
        for code in DEFAULT_ROLE_PERMISSIONS[role_name]:
            permission = permission_by_code.get(code)
            if permission is None:
                # Code not registered yet (module not built/migrated in
                # this environment) — nothing to link to. Safe no-op.
                continue
            role_permission_model.objects.get_or_create(role=role, permission=permission)
