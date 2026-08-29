from django.db import migrations


def backfill_role_permissions(apps, schema_editor):
    """
    Wires employee.*, attendance.*, and employee.salary.* onto every
    existing Organization's already-seeded default roles.

    Two gaps this closes at once:
      1. employee.*/attendance.* existed in the Permission catalog since
         apps.employees' own 0002_seed_permissions migration, but
         apps.accounts.roles.DEFAULT_ROLE_PERMISSIONS never referenced
         them until now — no role could use the Employees module.
      2. employee.salary.* is brand new (0004_seed_salary_permissions in
         this app).

    Same reasoning as apps/khata/migrations/0003_backfill_role_permissions.py:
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
    # rollback time; unlinking codes here would be destructive. The
    # seeding migrations' own reversal (deleting the Permission rows)
    # already cascades the RolePermission rows naturally.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("employees", "0004_seed_salary_permissions"),
    ]

    operations = [
        migrations.RunPython(backfill_role_permissions, noop_reverse),
    ]
