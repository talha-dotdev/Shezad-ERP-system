"""
Root URL configuration for Shezad Enterprise ERP.

Each Django app owns its own urls.py; this file only routes to them.
This keeps url structure readable as modules grow from Sprint 2 onward.
"""
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),

    # Sprint 1
    path("api/v1/auth/", include("apps.accounts.urls")),

    # Phase 2
    path("api/v1/customers/", include("apps.customers.urls")),

    # Phase 3 — Suppliers module
    path("api/v1/suppliers/", include("apps.suppliers.urls")),

    # API documentation
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/v1/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),

    # Sprint 2+ modules are wired in here as they are built:
    # path("api/v1/materials/", include("apps.materials.urls")),
    # path("api/v1/inventory/", include("apps.inventory.urls")),
    # path("api/v1/parties/", include("apps.parties.urls")),
    # path("api/v1/purchases/", include("apps.purchases.urls")),
    # path("api/v1/sales/", include("apps.sales.urls")),
    # path("api/v1/khata/", include("apps.khata.urls")),
    # path("api/v1/employees/", include("apps.employees.urls")),
    # path("api/v1/reports/", include("apps.reports.urls")),
]