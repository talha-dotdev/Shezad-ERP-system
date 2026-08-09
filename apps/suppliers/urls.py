from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.suppliers.views import (
    MaterialCategoryViewSet,
    SupplierCategoryViewSet,
    SupplierViewSet,
    SupplierDocumentViewSet,
)

router = DefaultRouter()
router.register(r'material-categories', MaterialCategoryViewSet)
router.register(r'supplier-categories', SupplierCategoryViewSet)
router.register(r'suppliers', SupplierViewSet)
router.register(r'supplier-documents', SupplierDocumentViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
