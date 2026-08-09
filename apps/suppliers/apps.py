from django.apps import AppConfig


class SuppliersConfig(AppConfig):
    """
    Config for the `suppliers` app.

    `suppliers` owns the Supplier entity and its lifecycle (create, update,
    search/filter/sort, archive/restore) — Phase 3 of the ERP build.
    Follows the same foundation every other app uses: UUID primary keys,
    created_at/updated_at, organization scoping, and soft delete, all via
    the abstract base models in apps.core.models.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.suppliers"
    label = "suppliers"
    verbose_name = "Suppliers"

    def ready(self):
        from . import signals  # noqa: F401
