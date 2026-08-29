from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.inventory.views import ItemViewSet, StockMovementViewSet, StockTransferViewSet, StockViewSet

router = DefaultRouter()
router.register(r"items", ItemViewSet, basename="item")
router.register(r"stock", StockViewSet, basename="stock")
router.register(r"movements", StockMovementViewSet, basename="stock-movement")
router.register(r"transfers", StockTransferViewSet, basename="stock-transfer")

urlpatterns = [
    path("", include(router.urls)),
]
