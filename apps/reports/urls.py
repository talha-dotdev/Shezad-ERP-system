from django.urls import path

from . import views

app_name = "reports"

urlpatterns = [
    path("org-info/", views.OrganizationInfoView.as_view(), name="org-info"),
    path("business-overview/", views.BusinessOverviewView.as_view(), name="business-overview"),
    path("sales/", views.SalesReportView.as_view(), name="sales-report"),
    path("purchases/", views.PurchaseReportView.as_view(), name="purchase-report"),
    path("inventory/", views.InventoryReportView.as_view(), name="inventory-report"),
    path("inventory/stock-movement/", views.StockMovementReportView.as_view(), name="stock-movement-report"),
    path("employees/", views.EmployeeReportView.as_view(), name="employee-report"),
    path("khata/", views.KhataReportView.as_view(), name="khata-report"),
    path("payments/", views.PaymentReportView.as_view(), name="payment-report"),
    path("returns-adjustments/", views.ReturnsAdjustmentsReportView.as_view(), name="returns-adjustments-report"),
    path("statements/customer/<uuid:customer_id>/", views.CustomerStatementReportView.as_view(), name="customer-statement"),
    path("statements/supplier/<uuid:supplier_id>/", views.SupplierStatementReportView.as_view(), name="supplier-statement"),
    path("statements/employee/<uuid:employee_id>/", views.EmployeeStatementReportView.as_view(), name="employee-statement"),
]
