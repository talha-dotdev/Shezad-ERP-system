from django.apps import AppConfig


class InventoryConfig(AppConfig):
    """
    Config for the `inventory` app.

    `inventory` owns Item (product/material master) and Stock (per-item,
    per-warehouse quantity) for Phase 1. Stock movements, transfers, and
    adjustments are deliberately out of scope until Phase 2+ (see the
    Inventory Module build plan). Built on the same foundation as every
    other app — UUID primary keys, created_at/updated_at, organization
    scoping, soft delete — via the abstract base models in
    apps.core.models. Reuses apps.core.Warehouse and
    apps.suppliers.MaterialCategory rather than redefining either.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.inventory"
    label = "inventory"
    verbose_name = "Inventory"
