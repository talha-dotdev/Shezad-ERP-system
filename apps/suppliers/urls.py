from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.suppliers.views import (
    MaterialCategoryViewSet,
    SupplierCategoryViewSet,
    SupplierViewSet,
    SupplierDocumentViewSet,
)

router = DefaultRouter()
router.register(r'material-categories', MaterialCategoryViewSet, basename='materialcategory')
router.register(r'supplier-categories', SupplierCategoryViewSet, basename='suppliercategory')
router.register(r'suppliers', SupplierViewSet, basename='supplier')
router.register(r'supplier-documents', SupplierDocumentViewSet, basename='supplierdocument')

urlpatterns = [
    path('', include(router.urls)),
]
