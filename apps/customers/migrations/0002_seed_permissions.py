from django.db import migrations


PERMISSION_CODES = [
    ("customer.view", "View customers"),
    ("customer.create", "Create customers"),
    ("customer.update", "Edit customers"),
    ("customer.delete", "Archive / restore customers"),
]


def seed_permissions(apps, schema_editor):
    """
    Registers the Customers module's permission codes in the existing,
    global Permission catalog (apps.accounts.Permission) so an Owner/Admin
    can grant them to Roles via the existing Role/RolePermission screens —
    no new permission system, just new rows in the one that already
    exists. Idempotent: safe to re-run.
    """
    Permission = apps.get_model("accounts", "Permission")
    for code, description in PERMISSION_CODES:
        Permission.objects.get_or_create(code=code, defaults={"description": description})


def unseed_permissions(apps, schema_editor):
    Permission = apps.get_model("accounts", "Permission")
    Permission.objects.filter(code__in=[code for code, _ in PERMISSION_CODES]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("customers", "0001_initial"),
        ("accounts", "0002_initial"),
    ]

    operations = [
        migrations.RunPython(seed_permissions, unseed_permissions),
    ]
