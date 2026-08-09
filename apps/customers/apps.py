from django.apps import AppConfig


class CustomersConfig(AppConfig):
    """
    Config for the `customers` app.

    `customers` owns the Customer entity and its lifecycle (create, update,
    search/filter/sort, archive/restore) — Phase 2 of the ERP build.
    Follows the same foundation every other app uses: UUID primary keys,
    created_at/updated_at, organization scoping, and soft delete, all via
    the abstract base models in apps.core.models (Database Architecture,
    Section 0 / Section 1).
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.customers"
    label = "customers"
    verbose_name = "Customers"

    def ready(self):
        from . import signals  # noqa: F401
