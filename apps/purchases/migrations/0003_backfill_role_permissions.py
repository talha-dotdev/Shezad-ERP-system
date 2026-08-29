from django.db import migrations


def backfill_role_permissions(apps, schema_editor):
    """
    Links the newly-registered purchase.* codes (0002_seed_permissions)
    onto every existing Organization's already-seeded default roles.

    Same reasoning as apps/inventory/migrations/0003_backfill_role_permissions.py:
    apps.accounts.signals seeds purchase permissions automatically for any
    *new* Organization created after this migration, because
    apps.accounts.roles.DEFAULT_ROLE_PERMISSIONS now includes them. But
    Organizations that already existed had their Role/RolePermission rows
    created before the Purchases module (and its permission codes)
    existed, so those roles need the same one-time backfill.
    seed_default_roles() is additive and idempotent — it only ever adds
    missing RolePermission links for roles that already exist, never
    touches ones an Owner has customized away from the default.
    """
    Permission = apps.get_model("accounts", "Permission")
    Role = apps.get_model("accounts", "Role")
    RolePermission = apps.get_model("accounts", "RolePermission")
    Organization = apps.get_model("core", "Organization")

    from apps.accounts.roles import seed_default_roles

    for organization in Organization.objects.all():
        seed_default_roles(
            organization,
            role_model=Role,
            permission_model=Permission,
            role_permission_model=RolePermission,
        )


def noop_reverse(apps, schema_editor):
    # Deliberately not reversed — see inventory's 0003 for the same
    # reasoning: an Owner may have already customized these roles by the
    # time this is rolled back, and unlinking purchase.* codes from them
    # here would be destructive. 0002_seed_permissions' own reversal
    # (deleting the Permission rows) already cascades the RolePermission
    # rows naturally.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("purchases", "0002_seed_permissions"),
    ]

    operations = [
        migrations.RunPython(backfill_role_permissions, noop_reverse),
    ]
