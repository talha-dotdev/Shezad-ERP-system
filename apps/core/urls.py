from django.urls import path
from rest_framework.routers import DefaultRouter

from .backup_views import (
    BackupRecordViewSet,
    BackupRunView,
    BackupSettingsView,
    BackupStatusView,
    BackupUploadView,
    RestoreRecordViewSet,
)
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
# Backup & Recovery history (list/retrieve + /backups/<id>/download/).
# GET only -- records are only ever created by BackupRunView, the
# run_scheduled_backups management command, or BackupUploadView, never
# through this router.
router.register(r"backups", BackupRecordViewSet, basename="backup")
# Restore & Recovery history + initiate. Deliberately registered under
# its own top-level "restores" prefix rather than nested under "backups/"
# -- DRF's router uses a generic `[^/.]+` lookup regex for pk (not a
# UUID-specific one), so a nested "backups/restores/" prefix would
# collide with BackupRecordViewSet's own "backups/<pk>/" detail route
# (Django tries urlpatterns top-to-bottom, and "restores" would happily
# match as a pk value). A separate top-level prefix sidesteps this
# entirely instead of relying on registration order.
router.register(r"restores", RestoreRecordViewSet, basename="restore")

urlpatterns = [
    # Settings module: human-readable resolved settings (registry defaults
    # + org overrides). Listed before router.urls so it isn't shadowed by
    # the "settings" SystemSettingViewSet prefix.
    path("settings-summary/", SettingsSummaryView.as_view(), name="settings-summary"),
    # Logo fix (Issue 4): unauthenticated branding lookup for the Login
    # page. Listed before router.urls for the same shadowing reason above.
    path("public/branding/", PublicBrandingView.as_view(), name="public-branding"),
    # Backup & Recovery (Settings -> Backup & Recovery). Listed before
    # router.urls so these literal path segments ("settings", "status",
    # "run", "upload") are matched before the router's own
    # "backups/<pk>/" detail route gets a chance to -- DRF's pk lookup
    # regex is generic (`[^/.]+`, not UUID-specific), so e.g. "run" would
    # otherwise be swallowed as if it were a BackupRecord id. Ordering in
    # this list is what prevents that, not the pk pattern itself.
    path("backups/settings/", BackupSettingsView.as_view(), name="backup-settings"),
    path("backups/status/", BackupStatusView.as_view(), name="backup-status"),
    path("backups/run/", BackupRunView.as_view(), name="backup-run"),
    path("backups/upload/", BackupUploadView.as_view(), name="backup-upload"),
] + router.urls

