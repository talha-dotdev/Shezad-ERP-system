from django.db import migrations


PERMISSION_CODES = [
    ("reports.view", "View Reports section, Business Overview, Sales/Purchase/Inventory/Returns reports"),
    ("reports.financial.view", "View Khata Report, Payment Report, and Customer/Supplier statements"),
    ("reports.employee.view", "View Employee Report and Employee salary statements"),
]


def seed_permissions(apps, schema_editor):
    """
    Registers the Reports module's permission codes in the existing,
    global Permission catalog (apps.accounts.Permission) — same pattern
    as every other module (apps.customers' 0002_seed_permissions,
    apps.employees' 0004_seed_salary_permissions, etc.). No new
    permission system: Reports reuses HasPermissionCode/Role/Permission
    exactly as they already exist (module brief Section 17). Idempotent:
    safe to re-run.

    Split into three codes (rather than one "reports.view" for
    everything) so sensitive data — employee salaries and financial
    balances/loans/adjustments — can be withheld from a role that only
    needs operational reports (Sales/Purchase/Inventory/Returns),
    matching the module brief's explicit requirement in Section 17.
    """
    Permission = apps.get_model("accounts", "Permission")
    for code, description in PERMISSION_CODES:
        Permission.objects.get_or_create(code=code, defaults={"description": description})


def unseed_permissions(apps, schema_editor):
    Permission = apps.get_model("accounts", "Permission")
    Permission.objects.filter(code__in=[code for code, _ in PERMISSION_CODES]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_initial"),
    ]

    operations = [
        migrations.RunPython(seed_permissions, unseed_permissions),
    ]
