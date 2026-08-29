from django.db import migrations


PERMISSION_CODES = [
    ("employee.view", "View employees, departments, and designations"),
    ("employee.create", "Create employees"),
    ("employee.update", "Edit employees, departments, and designations"),
    ("employee.delete", "Archive / restore employees"),
    ("attendance.view", "View attendance records"),
    ("attendance.create", "Mark attendance"),
    ("attendance.update", "Edit attendance records"),
    ("attendance.delete", "Delete attendance records"),
]


def seed_permissions(apps, schema_editor):
    """
    Registers the Employees module's permission codes in the existing,
    global Permission catalog (apps.accounts.Permission) so an Owner/Admin
    can grant them to Roles via the existing Role/RolePermission screens —
    no new permission system, just new rows in the one that already
    exists. Mirrors apps.customers.migrations.0002_seed_permissions and
    apps.suppliers's equivalent exactly. Idempotent: safe to re-run.

    Departments and Designations (lookup tables under this module) are
    deliberately gated by these same employee.* codes rather than getting
    their own — same reasoning as apps.suppliers's MaterialCategory/
    SupplierCategory reusing supplier.* codes (see apps/employees/views.py).
    """
    Permission = apps.get_model("accounts", "Permission")
    for code, description in PERMISSION_CODES:
        Permission.objects.get_or_create(code=code, defaults={"description": description})


def unseed_permissions(apps, schema_editor):
    Permission = apps.get_model("accounts", "Permission")
    Permission.objects.filter(code__in=[code for code, _ in PERMISSION_CODES]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("employees", "0001_initial"),
        ("accounts", "0002_initial"),
    ]

    operations = [
        migrations.RunPython(seed_permissions, unseed_permissions),
    ]
