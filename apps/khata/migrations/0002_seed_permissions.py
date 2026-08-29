from django.db import migrations

# Mirrors the module brief's Section 25 list exactly. Registered into the
# EXISTING apps.accounts.Permission catalog — no parallel permission
# system — same idempotent get_or_create pattern as
# apps/customers/migrations/0002_seed_permissions.py.
PERMISSION_CODES = [
    ("khata.view", "View Khata ledgers, statements, and transactions"),
    ("khata.payment", "Record Khata payments (employee, loan, other)"),
    ("khata.adjust", "Create and reverse manual Khata adjustments"),
    ("khata.loan.create", "Create loans (money lent / borrowed)"),
    ("khata.loan.repay", "Record loan repayments"),
    ("khata.loan.update", "Edit or cancel a loan"),
    ("khata.statement", "View and print Customer/Supplier/Employee/Loan statements"),
    ("khata.delete", "Reverse/void Khata financial records (never a hard delete)"),
]


def seed_permissions(apps, schema_editor):
    Permission = apps.get_model("accounts", "Permission")
    for code, description in PERMISSION_CODES:
        Permission.objects.get_or_create(code=code, defaults={"description": description})


def unseed_permissions(apps, schema_editor):
    Permission = apps.get_model("accounts", "Permission")
    Permission.objects.filter(code__in=[code for code, _ in PERMISSION_CODES]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("khata", "0001_initial"),
        ("accounts", "0009_rename_login_histo_user_id_5f8b3d_idx_login_histo_user_id_dc65a1_idx_and_more"),
    ]

    operations = [
        migrations.RunPython(seed_permissions, unseed_permissions),
    ]
