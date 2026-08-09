from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """
    Config for the `accounts` app.

    `accounts` owns authentication and the permission-group model:
    User, Role, Permission, RolePermission, UserRole — implementing the
    "roles are data, not hardcoded" architecture from the Database
    Architecture document (Section 3.4), so a future multi-tenant product
    can offer per-business custom roles without code changes.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"
    label = "accounts"
    verbose_name = "Accounts"

    def ready(self):
        from . import signals  # noqa: F401
