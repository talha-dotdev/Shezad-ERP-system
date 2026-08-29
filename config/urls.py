"""
Root URL configuration for Shezad Enterprise ERP.

Each Django app owns its own urls.py; this file only routes to them.
This keeps url structure readable as modules grow from Sprint 2 onward.
"""
from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.views.static import serve as serve_media
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),

    # Sprint 1
    path("api/v1/auth/", include("apps.accounts.urls")),

    # Core: Organizations, Warehouses, Settings, Audit Logs — router was
    # defined in apps/core/urls.py but never mounted here, so none of
    # these endpoints (including Warehouses, which Inventory Transfers
    # needs to populate its source/destination pickers) were reachable
    # over HTTP. Fixed as part of Inventory integration.
    path("api/v1/core/", include("apps.core.urls")),

    # Phase 2
    path("api/v1/customers/", include("apps.customers.urls")),

    # Phase 3 — Suppliers module
    path("api/v1/suppliers/", include("apps.suppliers.urls")),

    # Inventory module (Items + Stock, Phase 1)
    path("api/v1/inventory/", include("apps.inventory.urls")),

    # Employees / Basic HR module (Departments, Designations, Employees, Attendance)
    path("api/v1/employees/", include("apps.employees.urls")),

    # Purchases module (Purchase Orders, Goods Receipts, Returns, Supplier Bills/Payments)
    path("api/v1/purchases/", include("apps.purchases.urls")),

    # Sales module (Sales Orders, Deliveries, Returns, Payments)
    path("api/v1/sales/", include("apps.sales.urls")),

    # Khata module (Financial ledger: Payments, Adjustments, Loans, Employee/Customer/Supplier statements)
    path("api/v1/khata/", include("apps.khata.urls")),

    # Reports module (read-only reporting/analysis layer over existing ERP data)
    path("api/v1/reports/", include("apps.reports.urls")),

    # Pre-handover fix — generic autosave/Draft system (Problem 4)
    path("api/v1/drafts/", include("apps.drafts.urls")),

    # API documentation
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/v1/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),

    # Sprint 2+ modules are wired in here as they are built:
    # path("api/v1/materials/", include("apps.materials.urls")),
    # path("api/v1/parties/", include("apps.parties.urls")),
    # path("api/v1/reports/", include("apps.reports.urls")),
]

# Logo fix: this used to be `django.conf.urls.static.static(...)`, which is
# a silent no-op whenever settings.DEBUG is False. DEBUG here defaults to
# False (see config/settings.py) unless DJANGO_DEBUG=True is explicitly
# set in .env — so on any install that doesn't set that, EVERY /media/...
# URL (the company logo, employee photos, anything ImageField) 404s with
# no visible error anywhere. That's exactly what made the uploaded logo
# work in PDFs (reportlab reads the file straight off disk, never through
# HTTP) while the Sidebar/Login/AuthBrandPanel `<img>` tags silently kept
# falling back to "SE" — the image request itself was 404ing.
# Serving media directly through Django like this is fine for this
# project's current scale (a single-server in-house ERP); a larger-scale
# deployment should eventually put media behind nginx/WhiteNoise/S3
# instead, but that's a separate infra decision — in the meantime the
# logo (and every other uploaded image) must not silently break.
urlpatterns += [
    path("media/<path:path>", serve_media, {"document_root": settings.MEDIA_ROOT}),
]