from django.apps import AppConfig


class SalesConfig(AppConfig):
    """
    Config for the `sales` app.

    `sales` owns the Sales Order lifecycle (draft -> confirmed -> delivery
    -> completion), Sales Deliveries, Sales Returns, and Sales Payments.
    Follows the same foundation every other app uses: UUID primary keys,
    created_at/updated_at, organization scoping, and soft delete, all via
    the abstract base models in apps.core.models. Reuses apps.customers.
    Customer, apps.core.Warehouse, and apps.inventory.Item/services rather
    than redefining any of them.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.sales"
    label = "sales"
    verbose_name = "Sales"
