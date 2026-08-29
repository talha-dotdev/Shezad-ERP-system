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
Permission catalog are simply skipped — seed_default_roles() never
invents new Permission rows itself, it only wires up RolePermission
links for codes some other migration has already registered
(apps.customers' 0002_seed_permissions, apps.sales' 0002_seed_permissions,
apps.purchases' 0002_seed_permissions, apps.khata's 0002_seed_permissions,
and the `user.manage` / `role.manage` / `session.*` / `security.*` codes
seeded by this app's own migration below).

NOTE — Sales + Purchases integration: apps.sales and apps.purchases were
each independently developed with their own copy of this file, both built
on top of the same Customers/Suppliers/Inventory-only base. This merged
version unions both modules' additions (sale.* and purchase.*) into each
role's permission list. It also includes apps.employees' permission
codes (employee.*, attendance.*, employee.salary.*) — these were
previously missing entirely (the codes existed in the Permission
catalog via apps.employees' own migrations, but no role was ever
granted them, so no default role could use the Employees module at
all). apps/khata/migrations/0003_backfill_role_permissions.py and
apps/employees/migrations/0005_backfill_role_permissions.py both re-run
seed_default_roles() for every existing Organization so this fix (and
the khata.* / employee.salary.* additions) reach orgs that were created
before these codes existed, not just new ones.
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
        "inventory.view",
        "inventory.create",
        "inventory.update",
        "inventory.delete",
        "inventory.adjust",
        "inventory.transfer",
        "inventory.manage",
        "sale.view",
        "sale.create",
        "sale.update",
        "sale.delete",
        "sale.confirm",
        "sale.deliver",
        "sale.return",
        "sale.payment",
        "sale.cancel",
        "purchase.view",
        "purchase.create",
        "purchase.update",
        "purchase.delete",
        "purchase.receive",
        "purchase.return",
        "purchase.return_approve",
        "purchase.payment",
        "purchase.print",
        "khata.view",
        "khata.payment",
        "khata.adjust",
        "khata.loan.create",
        "khata.loan.repay",
        "khata.loan.update",
        "khata.statement",
        "khata.delete",
        # apps.employees was previously missing from this file entirely
        # (see this module's docstring) — its own migration already
        # seeds these codes, they just weren't wired to any role, which
        # meant no default role could use the Employees module at all.
        # Adding the full set here alongside khata.* since Employee
        # Salary/Khata now depends on it being usable.
        "employee.view",
        "employee.create",
        "employee.update",
        "employee.delete",
        "attendance.view",
        "attendance.create",
        "attendance.update",
        "attendance.delete",
        "employee.salary.view",
        "employee.salary.create",
        "employee.salary.update",
        "employee.salary.advance",
        "employee.salary.adjust",
        "employee.salary.receipt",
        # apps.reports (Reports module) — Owner sees every report,
        # including the sensitive employee/financial ones (Section 17).
        "reports.view",
        "reports.financial.view",
        "reports.employee.view",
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
        "inventory.view",
        "inventory.create",
        "inventory.update",
        "inventory.delete",
        "inventory.adjust",
        "inventory.transfer",
        "inventory.manage",
        "sale.view",
        "sale.create",
        "sale.update",
        "sale.delete",
        "sale.confirm",
        "sale.deliver",
        "sale.return",
        "sale.payment",
        "sale.cancel",
        "purchase.view",
        "purchase.create",
        "purchase.update",
        "purchase.delete",
        "purchase.receive",
        "purchase.return",
        "purchase.return_approve",
        "purchase.payment",
        "purchase.print",
        "khata.view",
        "khata.payment",
        "khata.adjust",
        "khata.loan.create",
        "khata.loan.repay",
        "khata.loan.update",
        "khata.statement",
        "employee.view",
        "employee.create",
        "employee.update",
        "employee.delete",
        "attendance.view",
        "attendance.create",
        "attendance.update",
        "attendance.delete",
        "employee.salary.view",
        "employee.salary.create",
        "employee.salary.update",
        "employee.salary.advance",
        "employee.salary.adjust",
        "employee.salary.receipt",
        # apps.reports — Manager gets full operational + sensitive
        # report access, same breadth as its underlying khata.*/
        # employee.salary.* grants above.
        "reports.view",
        "reports.financial.view",
        "reports.employee.view",
    ],
    CASHIER: [
        # Front-desk: records sales and takes payment, but doesn't
        # confirm/deliver/return or touch other parties' financials.
        # (Purchases module grants no purchase.* codes to Cashier.)
        "session.manage_own",
        "customer.view",
        "customer.create",
        "supplier.view",
        "inventory.view",
        "sale.view",
        "sale.create",
        "sale.payment",
        "khata.view",
        "khata.payment",
    ],
    SALESMAN: [
        # Creates and fulfils sales, but confirming/cancelling/payment
        # recording stays with Manager/Cashier/Accountant.
        # (Purchases module grants no purchase.* codes to Salesman.)
        "session.manage_own",
        "customer.view",
        "customer.create",
        "supplier.view",
        "inventory.view",
        "sale.view",
        "sale.create",
        "sale.update",
        "sale.deliver",
    ],
    ACCOUNTANT: [
        # Financial visibility (ledger/reports codes will slot in here as
        # those modules are built), but no ability to create/edit the
        # underlying party records.
        "session.manage_own",
        "security.audit_log.view",
        "customer.view",
        "supplier.view",
        "inventory.view",
        "sale.view",
        "sale.payment",
        "purchase.view",
        "purchase.payment",
        "purchase.print",
        "khata.view",
        "khata.payment",
        "khata.adjust",
        "khata.statement",
        "employee.view",
        "attendance.view",
        "employee.salary.view",
        "employee.salary.create",
        "employee.salary.advance",
        "employee.salary.adjust",
        "employee.salary.receipt",
        # apps.reports — Accountant already sees khata.*/employee.salary.*
        # data directly, so the equivalent report views are consistent,
        # not an escalation.
        "reports.view",
        "reports.financial.view",
        "reports.employee.view",
    ],
    AUDITOR: [
        # Read-only across the board, plus explicit audit-log access —
        # that visibility is the core of the role (SRS Section 5).
        "session.manage_own",
        "security.audit_log.view",
        "customer.view",
        "supplier.view",
        "inventory.view",
        "sale.view",
        "purchase.view",
        "khata.view",
        "khata.statement",
        "employee.view",
        "attendance.view",
        "employee.salary.view",
        "employee.salary.receipt",
        # apps.reports — Auditor is read-only across the board by design
        # (SRS Section 5); reports are exactly what an auditor needs.
        "reports.view",
        "reports.financial.view",
        "reports.employee.view",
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
