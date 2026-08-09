from django.apps import AppConfig


class CoreConfig(AppConfig):
    """
    Config for the `core` app.

    `core` owns the foundational, cross-cutting entities that every other
    app depends on: Organization (tenant boundary), Warehouse, AuditLog,
    SystemSetting, and the shared abstract base models (TimeStampedModel,
    OrganizationScopedModel, SoftDeleteModel) described in the Database
    Architecture document (Section 0 / Section 3).
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.core"
    label = "core"
    verbose_name = "Core"

    def ready(self):
        # Import signal handlers so they are registered when Django starts.
        # Safe to import here even if signals.py has no receivers yet.
        from . import signals  # noqa: F401
