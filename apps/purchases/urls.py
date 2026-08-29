from rest_framework.routers import DefaultRouter

from apps.purchases.views import (
    GoodsReceiptViewSet,
    PurchaseOrderViewSet,
    PurchaseReturnViewSet,
    SupplierBillViewSet,
)

app_name = "purchases"

router = DefaultRouter()
router.register(r"purchases", PurchaseOrderViewSet, basename="purchase")
router.register(r"receipts", GoodsReceiptViewSet, basename="goods-receipt")
router.register(r"returns", PurchaseReturnViewSet, basename="purchase-return")
router.register(r"supplier-bills", SupplierBillViewSet, basename="supplier-bill")

urlpatterns = router.urls
