from django.db import migrations


PERMISSION_CODES = [
    ("inventory.view", "View items and stock"),
    ("inventory.create", "Create inventory items"),
    ("inventory.update", "Edit inventory items"),
    ("inventory.delete", "Archive / restore inventory items"),
    ("inventory.adjust", "Adjust stock quantities (Phase 2)"),
    ("inventory.transfer", "Transfer stock between warehouses (Phase 3)"),
    ("inventory.manage", "Directly manage stock records (opening stock, corrections)"),
]


def seed_permissions(apps, schema_editor):
    """
    Registers the Inventory module's permission codes in the existing,
    global Permission catalog (apps.accounts.Permission) so an Owner/Admin
    can grant them to Roles via the existing Role/RolePermission screens —
    same pattern as apps.suppliers' 0002_seed_permissions migration.
    Idempotent: safe to re-run.
    """
    Permission = apps.get_model("accounts", "Permission")
    for code, description in PERMISSION_CODES:
        Permission.objects.get_or_create(code=code, defaults={"description": description})


def unseed_permissions(apps, schema_editor):
    Permission = apps.get_model("accounts", "Permission")
    Permission.objects.filter(code__in=[code for code, _ in PERMISSION_CODES]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("inventory", "0001_initial"),
        ("accounts", "0005_seed_default_roles"),
    ]

    operations = [
        migrations.RunPython(seed_permissions, unseed_permissions),
    ]
