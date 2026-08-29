from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.sales.views import (
    SalesDeliveryViewSet,
    SalesDocumentViewSet,
    SalesOrderViewSet,
    SalesPaymentViewSet,
    SalesReturnViewSet,
)

router = DefaultRouter()
router.register(r"orders", SalesOrderViewSet, basename="salesorder")
router.register(r"deliveries", SalesDeliveryViewSet, basename="salesdelivery")
router.register(r"returns", SalesReturnViewSet, basename="salesreturn")
router.register(r"payments", SalesPaymentViewSet, basename="salespayment")
router.register(r"documents", SalesDocumentViewSet, basename="salesdocument")

urlpatterns = [
    path("", include(router.urls)),
]
