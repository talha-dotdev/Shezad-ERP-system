from django.db import migrations


PERMISSION_CODES = [
    ("employee.salary.view", "View employee salary/Khata data, ledger entries, and advances"),
    ("employee.salary.create", "Record employee earnings and payments (salary, bonus, overtime, fine, deduction)"),
    ("employee.salary.update", "Cancel/correct posted salary or advance transactions"),
    ("employee.salary.advance", "Record employee salary advances"),
    ("employee.salary.adjust", "Post manual salary adjustments"),
    ("employee.salary.receipt", "View/print employee payment receipts"),
]


def seed_permissions(apps, schema_editor):
    """
    Registers the Employee Salary / Khata module's permission codes in
    the existing, global Permission catalog (apps.accounts.Permission)
    so an Owner/Admin can grant them to Roles via the existing
    Role/RolePermission screens — no new permission system, just new
    rows in the one that already exists. Mirrors
    apps.employees.migrations.0002_seed_permissions exactly. Idempotent:
    safe to re-run.
    """
    Permission = apps.get_model("accounts", "Permission")
    for code, description in PERMISSION_CODES:
        Permission.objects.get_or_create(code=code, defaults={"description": description})


def unseed_permissions(apps, schema_editor):
    Permission = apps.get_model("accounts", "Permission")
    Permission.objects.filter(code__in=[code for code, _ in PERMISSION_CODES]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("employees", "0003_employee_salary_khata"),
        ("accounts", "0002_initial"),
    ]

    operations = [
        migrations.RunPython(seed_permissions, unseed_permissions),
    ]
