import json

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import filters, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.branding import resolve_logo_url
from apps.core.pagination import StandardResultsPagination
from apps.core.permissions import HasPermissionCode, IsSameOrganization
from apps.core.views import OrgScopedQuerysetMixin
from apps.employees.models import Employee

from . import services
from .models import KhataAdjustment, KhataPayment, Loan, LoanDocument, LoanRepayment
from .serializers import (
    KhataAdjustmentCreateSerializer,
    KhataAdjustmentReverseSerializer,
    KhataAdjustmentSerializer,
    KhataPaymentCreateSerializer,
    KhataPaymentSerializer,
    LoanCreateSerializer,
    LoanDetailSerializer,
    LoanDocumentSerializer,
    LoanListSerializer,
    LoanRepaymentInputSerializer,
    LoanRepaymentSerializer,
)


def _translate_django_validation_error(exc):
    """Same translation apps.purchases.views / apps.inventory.views use —
    services.py raises django.core.exceptions.ValidationError so it stays
    usable outside DRF too; views translate it into a proper 400 here."""
    if hasattr(exc, "message_dict"):
        return DRFValidationError(exc.message_dict)
    return DRFValidationError({"detail": exc.messages if hasattr(exc, "messages") else str(exc)})


def _snapshot(serializer_class, instance, request):
    return json.loads(JSONRenderer().render(serializer_class(instance, context={"request": request}).data))


# ---------------------------------------------------------------------------
# Loans
# ---------------------------------------------------------------------------

class LoanViewSet(OrgScopedQuerysetMixin, viewsets.ModelViewSet):
    """
    Money lent / borrowed (module brief Section 11-18) — always kept
    separate from Sales/Purchases/Customer/Supplier balances.

    Permissions:
    - khata.view: list/retrieve/dashboard/statement
    - khata.loan.create: create
    - khata.loan.update: cancel/document upload
    - khata.loan.repay: repay/cancel-repayment
    """

    queryset = Loan.objects.all()
    http_method_names = ["get", "post", "head", "options"]  # no PUT/PATCH/DELETE — use cancel/repay actions instead
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    pagination_class = StandardResultsPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["loan_number", "counterparty_name", "reference"]
    ordering_fields = ["loan_date", "due_date", "created_at", "principal_amount"]
    ordering = ["-loan_date", "-created_at"]

    permission_code_map = {
        "list": "khata.view",
        "retrieve": "khata.view",
        "create": "khata.loan.create",
        "dashboard": "khata.view",
        "statement": "khata.statement",
        "cancel": "khata.loan.update",
        "upload_document": "khata.loan.update",
        "repay": "khata.loan.repay",
        "cancel_repayment": "khata.loan.repay",
    }

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == "list":
            return LoanListSerializer
        if self.action == "create":
            return LoanCreateSerializer
        return LoanDetailSerializer

    def get_queryset(self):
        queryset = super().get_queryset().prefetch_related("repayments", "documents")

        direction = self.request.query_params.get("direction")
        if direction:
            queryset = queryset.filter(direction=direction)

        status_param = self.request.query_params.get("status")
        if status_param:
            queryset = queryset.filter(status=status_param)

        date_from = self.request.query_params.get("date_from")
        if date_from:
            queryset = queryset.filter(loan_date__gte=date_from)
        date_to = self.request.query_params.get("date_to")
        if date_to:
            queryset = queryset.filter(loan_date__lte=date_to)

        outstanding_only = self.request.query_params.get("outstanding_only")
        if outstanding_only in ("1", "true", "True"):
            queryset = queryset.exclude(status__in=[Loan.FULLY_REPAID, Loan.CANCELLED])

        return queryset

    def create(self, request, *args, **kwargs):
        input_serializer = LoanCreateSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data
        try:
            loan = services.disburse_loan(organization=request.user.organization, user=request.user, **data)
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        return Response(LoanDetailSerializer(loan, context={"request": request}).data, status=201)

    @action(detail=True, methods=["post"])
    def repay(self, request, pk=None):
        loan = self.get_object()
        input_serializer = LoanRepaymentInputSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data
        try:
            services.record_loan_repayment(loan=loan, user=request.user, **data)
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        loan.refresh_from_db()
        return Response(LoanDetailSerializer(loan, context={"request": request}).data)

    @action(detail=True, methods=["post"], url_path="repayments/(?P<repayment_id>[^/.]+)/cancel")
    def cancel_repayment(self, request, pk=None, repayment_id=None):
        loan = self.get_object()
        repayment = LoanRepayment.objects.filter(loan=loan, id=repayment_id).first()
        if repayment is None:
            return Response({"detail": "Repayment not found."}, status=404)
        try:
            services.cancel_loan_repayment(repayment=repayment, reason=request.data.get("reason", ""), user=request.user)
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        loan.refresh_from_db()
        return Response(LoanDetailSerializer(loan, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        loan = self.get_object()
        try:
            services.cancel_loan(loan=loan, reason=request.data.get("reason", ""), user=request.user)
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        loan.refresh_from_db()
        return Response(LoanDetailSerializer(loan, context={"request": request}).data)

    @action(detail=True, methods=["get"])
    def statement(self, request, pk=None):
        loan = self.get_object()
        return Response(services.get_loan_statement(loan))

    @action(detail=True, methods=["post"], url_path="documents")
    def upload_document(self, request, pk=None):
        loan = self.get_object()
        serializer = LoanDocumentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document = LoanDocument.objects.create(
            organization=loan.organization,
            loan=loan,
            document_type=serializer.validated_data.get("document_type", LoanDocument.OTHER),
            file=serializer.validated_data["file"],
            notes=serializer.validated_data.get("notes", ""),
            uploaded_by=request.user,
        )
        return Response(LoanDocumentSerializer(document).data, status=201)

    @action(detail=False, methods=["get"])
    def dashboard(self, request):
        return Response(services.get_loan_dashboard_summary(request.user.organization))


# ---------------------------------------------------------------------------
# Khata Payments ("other" standalone receivables/payables only — see
# KhataPayment's model docstring for why employee/customer/supplier
# payments don't go through this table)
# ---------------------------------------------------------------------------

class KhataPaymentViewSet(OrgScopedQuerysetMixin, viewsets.ModelViewSet):
    queryset = KhataPayment.objects.all()
    http_method_names = ["get", "post", "head", "options"]
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    pagination_class = StandardResultsPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["payment_number", "reference", "account_name"]
    ordering_fields = ["payment_date", "created_at", "amount"]
    ordering = ["-payment_date", "-created_at"]

    permission_code_map = {
        "list": "khata.view",
        "retrieve": "khata.view",
        "create": "khata.payment",
        "cancel": "khata.payment",
    }

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action, "khata.view")
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == "create":
            return KhataPaymentCreateSerializer
        return KhataPaymentSerializer

    def get_queryset(self):
        queryset = super().get_queryset().select_related("recorded_by")

        payment_type = self.request.query_params.get("payment_type")
        if payment_type:
            queryset = queryset.filter(payment_type=payment_type)
        direction = self.request.query_params.get("direction")
        if direction:
            queryset = queryset.filter(direction=direction)
        payment_method = self.request.query_params.get("payment_method")
        if payment_method:
            queryset = queryset.filter(payment_method=payment_method)
        date_from = self.request.query_params.get("date_from")
        if date_from:
            queryset = queryset.filter(payment_date__gte=date_from)
        date_to = self.request.query_params.get("date_to")
        if date_to:
            queryset = queryset.filter(payment_date__lte=date_to)
        return queryset

    def create(self, request, *args, **kwargs):
        input_serializer = KhataPaymentCreateSerializer(data=request.data, context={"request": request})
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data
        try:
            payment = services.record_khata_payment(organization=request.user.organization, user=request.user, **data)
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        return Response(KhataPaymentSerializer(payment, context={"request": request}).data, status=201)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        payment = self.get_object()
        try:
            services.cancel_khata_payment(payment=payment, reason=request.data.get("reason", ""), user=request.user)
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        payment.refresh_from_db()
        return Response(KhataPaymentSerializer(payment, context={"request": request}).data)


# ---------------------------------------------------------------------------
# Employee Ledger
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Employee Khata statement — apps.employees owns all CRUD/actions for the
# actual ledger entries (record_credit/record_payment/advances/cancel,
# see /api/v1/employees/ledger-entries/ and /api/v1/employees/advances/).
# This is a thin read-only statement endpoint, matching
# CustomerStatementView/SupplierStatementView exactly.
# ---------------------------------------------------------------------------

class EmployeeStatementView(APIView):
    permission_classes = [IsAuthenticated, HasPermissionCode]
    required_permission_code = "khata.statement"

    def get(self, request, employee_id):
        employee = Employee.objects.filter(organization=request.user.organization, id=employee_id).first()
        if employee is None:
            return Response({"detail": "Employee not found."}, status=404)
        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")
        return Response(services.get_employee_statement(employee, date_from=date_from, date_to=date_to))


# ---------------------------------------------------------------------------
# Adjustments
# ---------------------------------------------------------------------------

class KhataAdjustmentViewSet(OrgScopedQuerysetMixin, viewsets.ModelViewSet):
    queryset = KhataAdjustment.objects.all()
    http_method_names = ["get", "post", "head", "options"]
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    pagination_class = StandardResultsPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["adjustment_number", "party_display_name", "reason", "reference"]
    ordering_fields = ["adjustment_date", "created_at", "amount"]
    ordering = ["-adjustment_date", "-created_at"]

    permission_code_map = {
        "list": "khata.view",
        "retrieve": "khata.view",
        "create": "khata.adjust",
        "reverse": "khata.adjust",
    }

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action, "khata.view")
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == "create":
            return KhataAdjustmentCreateSerializer
        return KhataAdjustmentSerializer

    def get_queryset(self):
        queryset = super().get_queryset().select_related("created_by")
        party_type = self.request.query_params.get("party_type")
        if party_type:
            queryset = queryset.filter(party_type=party_type)
        party_id = self.request.query_params.get("party_id")
        if party_id:
            queryset = queryset.filter(party_id=party_id)
        date_from = self.request.query_params.get("date_from")
        if date_from:
            queryset = queryset.filter(adjustment_date__gte=date_from)
        date_to = self.request.query_params.get("date_to")
        if date_to:
            queryset = queryset.filter(adjustment_date__lte=date_to)
        return queryset

    def create(self, request, *args, **kwargs):
        input_serializer = KhataAdjustmentCreateSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data
        try:
            adjustment = services.create_adjustment(organization=request.user.organization, user=request.user, **data)
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        return Response(KhataAdjustmentSerializer(adjustment, context={"request": request}).data, status=201)

    @action(detail=True, methods=["post"])
    def reverse(self, request, pk=None):
        adjustment = self.get_object()
        input_serializer = KhataAdjustmentReverseSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        try:
            reversal = services.reverse_adjustment(
                adjustment=adjustment, reason=input_serializer.validated_data.get("reason", ""), user=request.user
            )
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        return Response(KhataAdjustmentSerializer(reversal, context={"request": request}).data, status=201)


# ---------------------------------------------------------------------------
# Statements (Customer / Supplier) + Dashboard + Transactions — plain
# APIViews since these read computed dicts merged from several existing
# tables, not a queryset of one Khata-owned model (Section 28).
# ---------------------------------------------------------------------------

class CustomerStatementView(APIView):
    permission_classes = [IsAuthenticated, HasPermissionCode]
    required_permission_code = "khata.statement"

    def get(self, request, customer_id):
        from apps.customers.models import Customer

        customer = Customer.objects.filter(organization=request.user.organization, id=customer_id).first()
        if customer is None:
            return Response({"detail": "Customer not found."}, status=404)
        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")
        return Response(services.get_customer_statement(customer, date_from=date_from, date_to=date_to))


class SupplierStatementView(APIView):
    permission_classes = [IsAuthenticated, HasPermissionCode]
    required_permission_code = "khata.statement"

    def get(self, request, supplier_id):
        from apps.suppliers.models import Supplier

        supplier = Supplier.objects.filter(organization=request.user.organization, id=supplier_id).first()
        if supplier is None:
            return Response({"detail": "Supplier not found."}, status=404)
        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")
        return Response(services.get_supplier_statement(supplier, date_from=date_from, date_to=date_to))


class KhataDashboardView(APIView):
    permission_classes = [IsAuthenticated, HasPermissionCode]
    required_permission_code = "khata.view"

    def get(self, request):
        return Response(services.get_khata_dashboard_summary(request.user.organization))


class PaymentReceiptView(APIView):
    """
    Printable payment receipt (module brief Section 24) — deliberately a
    single generic endpoint rather than four near-identical ones, since a
    receipt is the same shape (who, amount, method, against what,
    remaining balance, date, receipt no, recorded by) regardless of
    whether the underlying payment is a KhataPayment (employee/other), a
    SalesPayment (customer — read directly, never duplicated into
    Khata), a PurchasePayment (supplier — same), or a LoanRepayment.
    """
    permission_classes = [IsAuthenticated, HasPermissionCode]
    required_permission_code = "khata.view"

    def get(self, request, source, payment_id):
        org = request.user.organization
        company = {
            "name": org.name,
            "logo_url": resolve_logo_url(org, request),
            "address": getattr(org, "address", ""),
            "phone": getattr(org, "phone", ""),
        }

        if source == "khata-payment":
            payment = KhataPayment.objects.filter(organization=org, id=payment_id).first()
            if payment is None:
                return Response({"detail": "Payment not found."}, status=404)
            data = {
                "company": company,
                "receipt_number": payment.payment_number,
                "direction": payment.direction,
                "party_label": "Received From" if payment.direction == KhataPayment.RECEIVED else "Paid To",
                "party_name": payment.account_name,
                "amount": payment.amount,
                "payment_method": payment.get_payment_method_display(),
                "against": "Outstanding Balance",
                "remaining_balance": None,
                "remaining_balance_label": "Remaining Balance",
                "payment_date": payment.payment_date,
                "recorded_by": payment.recorded_by.full_name if payment.recorded_by else "",
                "is_cancelled": payment.is_cancelled,
            }
        elif source == "employee-ledger-entry":
            # Employee payment receipts are apps.employees' own concern —
            # this proxies through so the frontend can use one generic
            # /khata/receipts/:source/:id route for every payment type,
            # without Khata re-deriving data apps.employees already
            # assembles correctly in its own `receipt` action.
            from apps.employees.models import EmployeeLedgerEntry

            entry = EmployeeLedgerEntry.objects.filter(organization=org, id=payment_id).select_related(
                "employee", "recorded_by"
            ).first()
            if entry is None:
                return Response({"detail": "Ledger entry not found."}, status=404)
            data = {
                "company": company,
                "receipt_number": str(entry.id)[:8].upper(),
                "direction": "paid" if entry.direction == EmployeeLedgerEntry.DEBIT else "received",
                "party_label": "Paid To" if entry.direction == EmployeeLedgerEntry.DEBIT else "Received From",
                "party_name": entry.employee.full_name,
                "amount": entry.amount,
                "payment_method": entry.get_payment_method_display() if entry.payment_method else "",
                "against": entry.get_entry_type_display(),
                "remaining_balance": entry.balance_after,
                "remaining_balance_label": "Employee Balance",
                "payment_date": entry.transaction_date,
                "recorded_by": entry.recorded_by.full_name if entry.recorded_by else "",
                "is_cancelled": entry.is_cancelled,
            }
        elif source == "sales-payment":
            from apps.customers.serializers import _current_balance
            from apps.sales.models import SalesPayment

            payment = SalesPayment.objects.filter(sale__organization=org, id=payment_id).select_related("sale__customer").first()
            if payment is None:
                return Response({"detail": "Payment not found."}, status=404)
            data = {
                "company": company,
                "receipt_number": payment.reference_number or str(payment.id)[:8].upper(),
                "direction": "received" if not payment.is_refund else "paid",
                "party_label": "Received From" if not payment.is_refund else "Refunded To",
                "party_name": payment.sale.customer.name,
                "amount": payment.amount,
                "payment_method": payment.get_payment_method_display(),
                "against": f"Sale #{payment.sale.sale_number}",
                "remaining_balance": _current_balance(payment.sale.customer),
                "remaining_balance_label": "Remaining Balance",
                "payment_date": payment.payment_date,
                "recorded_by": payment.recorded_by.full_name if payment.recorded_by else "",
                "is_cancelled": payment.is_cancelled,
            }
        elif source == "purchase-payment":
            from apps.purchases.models import PurchasePayment

            payment = PurchasePayment.objects.filter(purchase__organization=org, id=payment_id).select_related("purchase__supplier").first()
            if payment is None:
                return Response({"detail": "Payment not found."}, status=404)
            data = {
                "company": company,
                "receipt_number": payment.reference or str(payment.id)[:8].upper(),
                "direction": "paid",
                "party_label": "Paid To",
                "party_name": payment.purchase.supplier.company_name,
                "amount": payment.amount,
                "payment_method": payment.get_method_display(),
                "against": f"Purchase #{payment.purchase.purchase_number}",
                "remaining_balance": payment.purchase.supplier.current_balance,
                "remaining_balance_label": "Remaining Balance",
                "payment_date": payment.payment_date,
                "recorded_by": payment.recorded_by.full_name if payment.recorded_by else "",
                "is_cancelled": False,
            }
        elif source == "loan-repayment":
            repayment = LoanRepayment.objects.filter(organization=org, id=payment_id).select_related("loan").first()
            if repayment is None:
                return Response({"detail": "Repayment not found."}, status=404)
            loan = repayment.loan
            data = {
                "company": company,
                "receipt_number": loan.loan_number,
                "direction": "received" if loan.direction == Loan.LEND else "paid",
                "party_label": "Received From" if loan.direction == Loan.LEND else "Paid To",
                "party_name": loan.counterparty_name,
                "amount": repayment.amount,
                "payment_method": repayment.get_payment_method_display(),
                "against": f"Loan #{loan.loan_number}",
                "remaining_balance": loan.outstanding_amount,
                "remaining_balance_label": "Outstanding Loan",
                "payment_date": repayment.payment_date,
                "recorded_by": repayment.recorded_by.full_name if repayment.recorded_by else "",
                "is_cancelled": repayment.is_cancelled,
            }
        else:
            return Response({"detail": "Unknown receipt source."}, status=400)

        return Response(data)


class KhataTransactionsView(APIView):
    """
    Centralized Khata Transactions list (module brief Section 20) —
    merges every Khata-relevant money movement (Sales/Purchase payments
    and returns, Khata payments, adjustments, loan activity) into one
    flat, paginated, filterable feed. Deliberately a plain APIView, not
    a ModelViewSet, since there is no single backing table — it reads
    from several existing ones (Section 28: no duplicate transactions).
    """
    permission_classes = [IsAuthenticated, HasPermissionCode]
    required_permission_code = "khata.view"

    def get(self, request):
        import datetime as _dt

        from apps.customers.models import Customer
        from apps.suppliers.models import Supplier

        org = request.user.organization
        rows = []

        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")

        for customer in Customer.objects.filter(organization=org, is_deleted=False):
            statement = services.get_customer_statement(customer, date_from=date_from, date_to=date_to)
            for row in statement["rows"]:
                rows.append({**row, "account": customer.name, "account_type": "customer"})

        for supplier in Supplier.objects.filter(organization=org, is_deleted=False):
            statement = services.get_supplier_statement(supplier, date_from=date_from, date_to=date_to)
            for row in statement["rows"]:
                rows.append({**row, "account": supplier.company_name, "account_type": "supplier"})

        for employee in Employee.objects.filter(organization=org, is_deleted=False):
            statement = services.get_employee_statement(employee, date_from=date_from, date_to=date_to)
            for row in statement["rows"]:
                rows.append({**row, "account": employee.full_name, "account_type": "employee"})

        for loan in Loan.objects.filter(organization=org).exclude(status=Loan.CANCELLED):
            statement = services.get_loan_statement(loan)
            for row in statement["rows"]:
                if date_from and row["date"] < _dt.date.fromisoformat(date_from):
                    continue
                if date_to and row["date"] > _dt.date.fromisoformat(date_to):
                    continue
                rows.append({
                    **row, "account": loan.counterparty_name, "account_type": "loan",
                    "debit": row["amount"] if row["amount"] > 0 else 0,
                    "credit": -row["amount"] if row["amount"] < 0 else 0,
                    "balance": row["running_balance"],
                })

        account_type_filter = request.query_params.get("account_type")
        if account_type_filter:
            rows = [r for r in rows if r["account_type"] == account_type_filter]

        rows.sort(key=lambda r: r["date"], reverse=True)

        paginator = StandardResultsPagination()
        page = paginator.paginate_queryset(rows, request)
        return paginator.get_paginated_response(page)
