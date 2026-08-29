from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.khata.views import (
    CustomerStatementView,
    EmployeeStatementView,
    KhataAdjustmentViewSet,
    KhataDashboardView,
    KhataPaymentViewSet,
    KhataTransactionsView,
    LoanViewSet,
    PaymentReceiptView,
    SupplierStatementView,
)

app_name = "khata"

router = DefaultRouter()
router.register(r"loans", LoanViewSet, basename="loan")
router.register(r"payments", KhataPaymentViewSet, basename="khata-payment")
router.register(r"adjustments", KhataAdjustmentViewSet, basename="khata-adjustment")

urlpatterns = [
    path("dashboard/", KhataDashboardView.as_view(), name="dashboard"),
    path("transactions/", KhataTransactionsView.as_view(), name="transactions"),
    path("statements/customer/<uuid:customer_id>/", CustomerStatementView.as_view(), name="customer-statement"),
    path("statements/supplier/<uuid:supplier_id>/", SupplierStatementView.as_view(), name="supplier-statement"),
    path("statements/employee/<uuid:employee_id>/", EmployeeStatementView.as_view(), name="employee-statement"),
    path("receipts/<str:source>/<uuid:payment_id>/", PaymentReceiptView.as_view(), name="payment-receipt"),
] + router.urls
