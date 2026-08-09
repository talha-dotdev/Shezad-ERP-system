from rest_framework.routers import DefaultRouter

from .views import AuditLogViewSet, OrganizationViewSet, SystemSettingViewSet, WarehouseViewSet

app_name = "core"

router = DefaultRouter()
router.register(r"organizations", OrganizationViewSet, basename="organization")
router.register(r"warehouses", WarehouseViewSet, basename="warehouse")
router.register(r"settings", SystemSettingViewSet, basename="setting")
router.register(r"audit-logs", AuditLogViewSet, basename="auditlog")

urlpatterns = router.urls
