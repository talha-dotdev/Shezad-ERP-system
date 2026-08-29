from django.db import migrations


def backfill_role_permissions(apps, schema_editor):
    """
    Links the newly-registered khata.* codes (0002_seed_permissions) onto
    every existing Organization's already-seeded default roles. Same
    reasoning as apps/purchases/migrations/0003_backfill_role_permissions.py
    and apps/inventory's equivalent: apps.accounts.signals seeds khata
    permissions automatically for any *new* Organization created after
    this migration (apps.accounts.roles.DEFAULT_ROLE_PERMISSIONS now
    includes them), but Organizations that already existed had their
    Role/RolePermission rows created before Khata's permission codes
    existed, so they need this one-time backfill.
    seed_default_roles() is additive/idempotent — only adds missing
    RolePermission links for roles that already exist, never touches a
    role an Owner has already customized.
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
    # Not reversed — an Owner may have already customized these roles by
    # rollback time; unlinking khata.* codes here would be destructive.
    # 0002_seed_permissions' own reversal (deleting the Permission rows)
    # already cascades the RolePermission rows naturally.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("khata", "0002_seed_permissions"),
    ]

    operations = [
        migrations.RunPython(backfill_role_permissions, noop_reverse),
    ]
