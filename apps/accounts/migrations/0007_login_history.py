import uuid

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


LOGIN_HISTORY_PERMISSION = (
    "security.login_history.view_others",
    "View other users' login history, not just your own (SRS Phase 8)",
)
# Same roles the Phase 6 seed (0005_seed_default_roles) already grants
# session.manage_others and security.audit_log.view to — cross-account
# visibility belongs to the same tier of roles for the same reason.
GRANTED_TO_ROLES = ["Owner", "Manager"]


def seed_login_history_permission(apps, schema_editor):
    """
    Phase 8 — registers `security.login_history.view_others` and grants
    it to the Owner/Manager roles on every existing Organization, so
    those roles can review any user's login history immediately, not
    just their own. Uses get_or_create throughout, same as
    0005_seed_default_roles, so this is safe to run against an
    Owner-customized role set without clobbering anything.
    """
    Permission = apps.get_model("accounts", "Permission")
    Role = apps.get_model("accounts", "Role")
    RolePermission = apps.get_model("accounts", "RolePermission")

    code, description = LOGIN_HISTORY_PERMISSION
    permission, _ = Permission.objects.get_or_create(code=code, defaults={"description": description})

    for role in Role.objects.filter(name__in=GRANTED_TO_ROLES):
        RolePermission.objects.get_or_create(role=role, permission=permission)


def unseed_login_history_permission(apps, schema_editor):
    Permission = apps.get_model("accounts", "Permission")
    Permission.objects.filter(code=LOGIN_HISTORY_PERMISSION[0]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0006_user_session"),
    ]

    operations = [
        migrations.CreateModel(
            name="LoginHistory",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("phone_attempted", models.CharField(max_length=32)),
                ("was_successful", models.BooleanField()),
                (
                    "failure_reason",
                    models.CharField(
                        blank=True,
                        choices=[
                            ("unknown_account", "No account with that phone number"),
                            ("invalid_password", "Incorrect password"),
                            ("account_inactive", "Account is deactivated"),
                            ("two_factor_invalid", "Incorrect or expired two-factor code"),
                            ("rate_limited", "Too many attempts — temporarily rate limited"),
                        ],
                        max_length=32,
                    ),
                ),
                ("used_two_factor", models.BooleanField(default=False)),
                ("browser", models.CharField(blank=True, max_length=64)),
                ("device", models.CharField(blank=True, max_length=64)),
                ("user_agent", models.TextField(blank=True)),
                ("ip_address", models.GenericIPAddressField(blank=True, null=True)),
                ("login_at", models.DateTimeField(auto_now_add=True)),
                ("logout_at", models.DateTimeField(blank=True, null=True)),
                (
                    "session",
                    models.OneToOneField(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="login_history_entry",
                        to="accounts.usersession",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="login_history",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "login_history",
                "verbose_name": "Login History Entry",
                "verbose_name_plural": "Login History",
                "ordering": ["-login_at"],
            },
        ),
        migrations.AddIndex(
            model_name="loginhistory",
            index=models.Index(fields=["user", "login_at"], name="login_histo_user_id_5f8b3d_idx"),
        ),
        migrations.AddIndex(
            model_name="loginhistory",
            index=models.Index(fields=["was_successful", "login_at"], name="login_histo_was_suc_2c917e_idx"),
        ),
        migrations.RunPython(seed_login_history_permission, unseed_login_history_permission),
    ]
