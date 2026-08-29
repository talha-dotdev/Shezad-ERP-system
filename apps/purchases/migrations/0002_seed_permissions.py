from django.db import migrations


PERMISSION_CODES = [
    ("purchase.view", "View purchase orders"),
    ("purchase.create", "Create purchase orders"),
    ("purchase.update", "Edit purchase orders"),
    ("purchase.delete", "Delete/cancel purchase orders"),
    ("purchase.receive", "Record goods receipts against a purchase order"),
    ("purchase.return", "Create purchase returns"),
    ("purchase.return_approve", "Approve/process purchase returns"),
    ("purchase.payment", "Record payments against a purchase order"),
    ("purchase.print", "Print/download the ERP-generated purchase invoice"),
]


def seed_permissions(apps, schema_editor):
    """
    Registers the Purchases module's permission codes in the existing,
    global Permission catalog (apps.accounts.Permission) — same pattern
    as apps/customers/migrations/0002_seed_permissions.py. No new
    permission system; just new rows in the one that already exists.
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
        ("purchases", "0001_initial"),
        ("accounts", "0009_rename_login_histo_user_id_5f8b3d_idx_login_histo_user_id_dc65a1_idx_and_more"),
    ]

    operations = [
        migrations.RunPython(seed_permissions, unseed_permissions),
    ]
