from django.db import migrations


PERMISSION_CODES = [
    ("sale.view", "View sales orders"),
    ("sale.create", "Create sales orders"),
    ("sale.update", "Edit draft sales orders"),
    ("sale.delete", "Archive / restore sales orders"),
    ("sale.confirm", "Confirm sales orders"),
    ("sale.deliver", "Record sales deliveries"),
    ("sale.return", "Request, approve, and process sales returns"),
    ("sale.payment", "Record sales payments"),
    ("sale.cancel", "Cancel sales orders"),
]


def seed_permissions(apps, schema_editor):
    """
    Registers the Sales module's permission codes in the existing, global
    Permission catalog (apps.accounts.Permission) so an Owner/Admin can
    grant them to Roles via the existing Role/RolePermission screens —
    same pattern as apps.suppliers'/apps.inventory's 0002_seed_permissions
    migrations. Idempotent: safe to re-run.
    """
    Permission = apps.get_model("accounts", "Permission")
    for code, description in PERMISSION_CODES:
        Permission.objects.get_or_create(code=code, defaults={"description": description})


def unseed_permissions(apps, schema_editor):
    Permission = apps.get_model("accounts", "Permission")
    Permission.objects.filter(code__in=[code for code, _ in PERMISSION_CODES]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("sales", "0001_initial"),
        ("accounts", "0005_seed_default_roles"),
    ]

    operations = [
        migrations.RunPython(seed_permissions, unseed_permissions),
    ]
