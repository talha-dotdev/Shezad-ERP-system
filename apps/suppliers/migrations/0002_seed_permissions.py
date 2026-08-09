from django.db import migrations


PERMISSION_CODES = [
    ("supplier.view", "View suppliers"),
    ("supplier.create", "Create suppliers"),
    ("supplier.update", "Edit suppliers"),
    ("supplier.delete", "Archive / restore suppliers"),
    ("supplier.block", "Block suppliers"),
    ("supplier.modify_financials", "Modify supplier financial information"),
    ("supplier.verify_document", "Verify supplier documents"),
]


def seed_permissions(apps, schema_editor):
    """
    Registers the Suppliers module's permission codes in the existing,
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
        ("suppliers", "0001_initial"),
        ("accounts", "0005_seed_default_roles"),
    ]

    operations = [
        migrations.RunPython(seed_permissions, unseed_permissions),
    ]
