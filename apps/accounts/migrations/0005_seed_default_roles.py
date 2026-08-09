from django.db import migrations


ACCOUNTS_OWNED_PERMISSION_CODES = [
    ("user.manage", "Create, edit, and deactivate user accounts"),
    ("role.manage", "Create roles and assign permissions to them"),
    ("session.manage_own", "View and revoke this user's own active sessions/devices"),
    ("session.manage_others", "View and revoke any user's active sessions/devices (SRS Phase 7)"),
    ("security.audit_log.view", "View the organization's security audit log (SRS Phase 10)"),
    ("security.owner_settings", "Access Owner-only settings and financial/permission changes (SRS Phase 11)"),
]


def seed_permissions_and_roles(apps, schema_editor):
    """
    Phase 6 — Role Based Security.

    1. Registers this app's own permission codes in the global Permission
       catalog (same idempotent get_or_create pattern as
       apps.customers.migrations.0002_seed_permissions).
    2. Seeds the six SRS-defined roles (Owner, Manager, Cashier, Salesman,
       Accountant, Auditor) for every Organization that already exists,
       each wired up per apps.accounts.roles.DEFAULT_ROLE_PERMISSIONS.

    Uses the historical (`apps.get_model`) versions of the models, per
    Django's data-migration convention, and the same
    apps.accounts.roles.seed_default_roles() helper the post_save signal
    uses for organizations created *after* this migration runs — so both
    paths stay in sync from one definition.
    """
    Permission = apps.get_model("accounts", "Permission")
    Role = apps.get_model("accounts", "Role")
    RolePermission = apps.get_model("accounts", "RolePermission")
    Organization = apps.get_model("core", "Organization")

    for code, description in ACCOUNTS_OWNED_PERMISSION_CODES:
        Permission.objects.get_or_create(code=code, defaults={"description": description})

    # Import deliberately deferred and wrapped: this module also runs
    # under `manage.py test`/CI against historical model state, and the
    # real seed_default_roles() only touches DB rows through the
    # historical model classes passed in below, never the live import —
    # importing the module itself (for DEFAULT_ROLE_PERMISSIONS, a plain
    # dict) is safe regardless.
    from apps.accounts.roles import seed_default_roles

    for organization in Organization.objects.all():
        seed_default_roles(
            organization,
            role_model=Role,
            permission_model=Permission,
            role_permission_model=RolePermission,
        )


def unseed_permissions(apps, schema_editor):
    # Deliberately does NOT delete the Role/RolePermission rows created
    # above — an Owner may have already customized them (renamed a role,
    # added extra permissions, assigned users) by the time anyone reverses
    # this migration, and silently deleting that would be destructive.
    # Only the permission codes this migration itself registered are
    # removed, matching apps.customers' 0002_seed_permissions convention.
    Permission = apps.get_model("accounts", "Permission")
    Permission.objects.filter(
        code__in=[code for code, _ in ACCOUNTS_OWNED_PERMISSION_CODES]
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0004_two_factor_auth"),
        ("customers", "0002_seed_permissions"),
    ]

    operations = [
        migrations.RunPython(seed_permissions_and_roles, unseed_permissions),
    ]
