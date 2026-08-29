from django.apps import AppConfig


class PurchasesConfig(AppConfig):
    """
    Config for the `purchases` app.

    `purchases` owns the Purchase workflow: PurchaseOrder -> GoodsReceipt
    -> Inventory Stock Movement, and PurchaseOrder -> PurchaseReturn ->
    Inventory Stock Movement, plus PurchasePayment (a transitional
    integration point until a dedicated Khata/financial module exists)
    and SupplierBill (the original supplier-provided invoice document).

    Deliberately reuses apps.suppliers.Supplier, apps.inventory.Item, and
    apps.inventory.services (receive_stock/return_stock_to_supplier) rather than
    redefining any of them — see each model's docstring for the exact
    integration point. Built on the same foundation as every other app —
    UUID primary keys, created_at/updated_at, organization scoping — via
    the abstract base models in apps.core.models.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.purchases"
    label = "purchases"
    verbose_name = "Purchases"
