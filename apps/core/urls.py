from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    AuditLogViewSet,
    OrganizationViewSet,
    PublicBrandingView,
    SettingsSummaryView,
    SystemSettingViewSet,
    WarehouseViewSet,
)

app_name = "core"

router = DefaultRouter()
router.register(r"organizations", OrganizationViewSet, basename="organization")
router.register(r"warehouses", WarehouseViewSet, basename="warehouse")
router.register(r"settings", SystemSettingViewSet, basename="setting")
router.register(r"audit-logs", AuditLogViewSet, basename="auditlog")

urlpatterns = [
    # Settings module: human-readable resolved settings (registry defaults
    # + org overrides). Listed before router.urls so it isn't shadowed by
    # the "settings" SystemSettingViewSet prefix.
    path("settings-summary/", SettingsSummaryView.as_view(), name="settings-summary"),
    # Logo fix (Issue 4): unauthenticated branding lookup for the Login
    # page. Listed before router.urls for the same shadowing reason above.
    path("public/branding/", PublicBrandingView.as_view(), name="public-branding"),
] + router.urls
