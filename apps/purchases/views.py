import json

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Sum
from django.utils import timezone
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import JSONRenderer

from apps.accounts.permissions import require_owner_verification
from apps.accounts.sensitive_actions import EDIT_LOCKED_PURCHASE
from apps.core.models import AuditLog
from apps.core.permissions import HasPermissionCode, IsSameOrganization
from apps.core.pagination import StandardResultsPagination
from apps.purchases import services
from apps.purchases.models import (
    GoodsReceipt,
    PurchaseOrder,
    PurchasePayment,
    PurchaseReturn,
    SupplierBill,
)
from apps.purchases.serializers import (
    GoodsReceiptCreateSerializer,
    GoodsReceiptSerializer,
    PurchaseOrderDetailSerializer,
    PurchaseOrderListSerializer,
    PurchasePaymentInputSerializer,
    PurchasePaymentSerializer,
    PurchaseReturnCreateSerializer,
    PurchaseReturnSerializer,
    SupplierBillSerializer,
)
from rest_framework.response import Response


def _snapshot(serializer_class, instance, request):
    """Plain-JSON-safe snapshot for AuditLog.after_value/before_value —
    same JSONRenderer round-trip apps/customers/views.py uses, so UUID
    and Decimal fields serialize the same way the API itself renders
    them rather than a second, possibly-inconsistent encoder."""
    return json.loads(JSONRenderer().render(serializer_class(instance, context={"request": request}).data))


def _edit_lock_target_id(instance_id, validated_data):
    """
    Per user request — the canonical string
    apps.accounts.permissions.require_owner_verification binds the
    "edit an already-locked (non-Draft) Purchase" Owner-OTP to. Same
    approach as apps.sales.views._edit_lock_target_id: the record's id
    plus a deterministic JSON snapshot of the exact fields being
    submitted, so a different edit needs its own fresh Owner-OTP.
    """
    from decimal import Decimal

    def _default(value):
        if isinstance(value, Decimal):
            return str(value)
        if hasattr(value, "pk"):  # FK model instances (Item, Supplier, Warehouse, ...)
            return str(value.pk)
        return str(value)

    canonical = json.dumps(validated_data, sort_keys=True, default=_default)
    return f"{instance_id}:{canonical}"


def _write_audit_log(request, action_type, entity_table, instance, serializer_class, before_value=None, reason=""):
    """
    Records a Purchases-module event in the existing, shared AuditLog
    table (apps.core.models.AuditLog) — same mechanism
    apps/customers/views.py already established, not a new logging
    system. AuditLog has no RECEIVE/RETURN/PAYMENT action type of its
    own (see AuditLog.ACTION_CHOICES); receiving/returning maps to
    ADJUST (they adjust quantities/balances), a new payment or return
    request maps to CREATE, and cancellations map to CANCEL.
    """
    AuditLog.objects.create(
        organization_id=request.user.organization_id,
        actor=request.user,
        action_type=action_type,
        entity_table=entity_table,
        entity_id=instance.id,
        before_value=before_value,
        after_value=_snapshot(serializer_class, instance, request),
        reason=reason,
        ip_address=request.META.get("REMOTE_ADDR"),
    )


def _translate_django_validation_error(exc):
    """Same translation apps.inventory.views uses — services.py raises
    django.core.exceptions.ValidationError so it stays usable outside
    DRF too; views translate it into a proper 400 here."""
    if hasattr(exc, "message_dict"):
        return DRFValidationError(exc.message_dict)
    return DRFValidationError({"detail": exc.messages if hasattr(exc, "messages") else str(exc)})


class PurchaseOrderViewSet(viewsets.ModelViewSet):
    """
    Purchase Order CRUD + workflow actions.

    Permissions:
    - purchase.view: list/retrieve/dashboard
    - purchase.create: create
    - purchase.update: update, order (Draft->Ordered), cancel
    - purchase.delete: destroy (Draft only — see perform_destroy)
    - purchase.receive: receive action
    - purchase.return: create-return action
    - purchase.payment: record-payment action
    """

    queryset = PurchaseOrder.objects.none()
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    pagination_class = StandardResultsPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["purchase_number", "supplier__company_name", "notes"]
    ordering_fields = ["order_date", "created_at", "grand_total", "purchase_number", "due_date"]
    ordering = ["-created_at"]

    permission_code_map = {
        "list": "purchase.view",
        "retrieve": "purchase.view",
        "create": "purchase.create",
        "update": "purchase.update",
        "partial_update": "purchase.update",
        "destroy": "purchase.delete",
        "dashboard": "purchase.view",
        "order": "purchase.update",
        "cancel": "purchase.update",
        "receive": "purchase.receive",
        "goods_receipts": "purchase.view",
        "create_return": "purchase.return",
        "returns": "purchase.view",
        "record_payment": "purchase.payment",
        "payments": "purchase.view",
    }

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == "list":
            return PurchaseOrderListSerializer
        return PurchaseOrderDetailSerializer

    def get_queryset(self):
        org = self.request.user.organization
        queryset = PurchaseOrder.objects.filter(organization=org).select_related(
            "supplier", "warehouse", "created_by"
        )
        if self.action not in ("list",):
            return queryset.prefetch_related("items", "items__item")

        supplier_param = self.request.query_params.get("supplier")
        if supplier_param:
            queryset = queryset.filter(supplier_id=supplier_param)

        status_param = self.request.query_params.get("status")
        if status_param:
            queryset = queryset.filter(status=status_param.upper())

        payment_status_param = self.request.query_params.get("payment_status")
        if payment_status_param:
            queryset = queryset.filter(payment_status=payment_status_param.upper())

        date_from = self.request.query_params.get("date_from")
        if date_from:
            queryset = queryset.filter(order_date__gte=date_from)
        date_to = self.request.query_params.get("date_to")
        if date_to:
            queryset = queryset.filter(order_date__lte=date_to)

        item_param = self.request.query_params.get("item")
        if item_param:
            queryset = queryset.filter(items__item_id=item_param)

        min_amount = self.request.query_params.get("min_amount")
        if min_amount:
            queryset = queryset.filter(grand_total__gte=min_amount)
        max_amount = self.request.query_params.get("max_amount")
        if max_amount:
            queryset = queryset.filter(grand_total__lte=max_amount)

        return queryset.distinct()

    def perform_create(self, serializer):
        instance = serializer.save()
        _write_audit_log(self.request, AuditLog.ACTION_CREATE, "purchase_orders", instance, PurchaseOrderDetailSerializer)

    def perform_update(self, serializer):
        """
        Per user request — editing used to always be allowed for header
        fields regardless of status, but items were hard-blocked outside
        Draft. Now: a Cancelled purchase can't be edited at all; a
        still-Draft purchase is edited freely as before (no OTP); any
        other status (Ordered/Partially Received/Received) now requires
        Owner-OTP verification before the edit is applied — the code
        goes to the Owner, bound to the exact fields being submitted
        (_edit_lock_target_id), so a different edit needs its own fresh
        approval.

        Caveat (documented, not hidden): editing items/costs on a
        purchase that's already been (partially) received does NOT
        retroactively adjust the StockMovement rows that receipt already
        posted, nor the landed-cost allocation baked into them at that
        time — this corrects the purchase's own record, it is not an
        automatic reversal of downstream inventory effects.
        """
        instance = serializer.instance
        if instance.status == PurchaseOrder.CANCELLED:
            raise DRFValidationError({"status": "A cancelled purchase order cannot be edited."})

        before = _snapshot(PurchaseOrderDetailSerializer, instance, self.request)

        if instance.status != PurchaseOrder.DRAFT:
            target_id = _edit_lock_target_id(instance.id, serializer.validated_data)
            require_owner_verification(self.request, EDIT_LOCKED_PURCHASE, target_id)

        updated = serializer.save()
        _write_audit_log(
            self.request, AuditLog.ACTION_UPDATE, "purchase_orders", updated, PurchaseOrderDetailSerializer, before_value=before
        )

    def perform_destroy(self, instance):
        if instance.status != PurchaseOrder.DRAFT:
            raise DRFValidationError(
                {"status": "Only a Draft purchase order can be deleted. Cancel it instead."}
            )
        before = _snapshot(PurchaseOrderDetailSerializer, instance, self.request)
        instance_id = instance.id
        instance.delete()
        AuditLog.objects.create(
            organization_id=self.request.user.organization_id,
            actor=self.request.user,
            action_type=AuditLog.ACTION_CANCEL,
            entity_table="purchase_orders",
            entity_id=instance_id,
            before_value=before,
            after_value={"deleted": True},
            ip_address=self.request.META.get("REMOTE_ADDR"),
        )

    @action(detail=False, methods=["get"])
    def dashboard(self, request):
        """Purchase Dashboard — real aggregates only, no fabricated numbers."""
        org = request.user.organization
        purchases = PurchaseOrder.objects.filter(organization=org)
        today = timezone.localdate()
        this_month = purchases.filter(order_date__year=today.year, order_date__month=today.month)

        # Integration phase (main Dashboard KPI grid — module brief
        # Section 15/16): mirrors SalesOrderViewSet.dashboard's own
        # today_sales_total/today_sales_count above so the Dashboard can
        # show "Today's Purchases" with the same real-aggregates
        # discipline, instead of a value that doesn't exist yet.
        today_purchases_total = (
            purchases.exclude(status=PurchaseOrder.CANCELLED).filter(order_date=today)
            .aggregate(total=Sum("grand_total"))["total"] or 0
        )
        today_purchases_count = purchases.exclude(status=PurchaseOrder.CANCELLED).filter(order_date=today).count()
        pending = purchases.filter(status__in=[PurchaseOrder.DRAFT, PurchaseOrder.ORDERED, PurchaseOrder.PARTIALLY_RECEIVED])
        completed = purchases.filter(status=PurchaseOrder.COMPLETED)
        totals = purchases.exclude(status=PurchaseOrder.CANCELLED).aggregate(total_value=Sum("grand_total"))
        returns_total = PurchaseReturn.objects.filter(
            organization=org, status=PurchaseReturn.PROCESSED
        ).aggregate(total=Sum("total_return_amount"))

        from apps.suppliers.models import Supplier

        # Outstanding Supplier Payable = money the company still owes.
        # A supplier's current_balance CAN legitimately go negative (e.g.
        # goods were returned after being paid for in full — the
        # supplier now owes US a refund), but that's a credit, not a
        # payable, so it must not drag this total below zero or make it
        # negative. Each supplier's contribution is floored at 0 before
        # summing — this is the correct definition of "amount owed", not
        # a display-layer abs() hiding the real number.
        outstanding_payable = sum(
            balance for balance in
            Supplier.objects.filter(organization=org).values_list("current_balance", flat=True)
            if balance and balance > 0
        )

        pending_receiving = purchases.filter(
            status__in=[PurchaseOrder.ORDERED, PurchaseOrder.PARTIALLY_RECEIVED]
        ).count()

        non_cancelled = purchases.exclude(status=PurchaseOrder.CANCELLED)
        payment_status_breakdown = {
            "unpaid": non_cancelled.filter(payment_status=PurchaseOrder.UNPAID).count(),
            "partially_paid": non_cancelled.filter(payment_status=PurchaseOrder.PARTIALLY_PAID).count(),
            "paid": non_cancelled.filter(payment_status=PurchaseOrder.PAID).count(),
            "overdue": non_cancelled.filter(payment_status=PurchaseOrder.OVERDUE).count(),
        }

        top_suppliers = list(
            non_cancelled.values("supplier__id", "supplier__company_name")
            .annotate(total=Sum("grand_total"))
            .order_by("-total")[:5]
        )
        top_suppliers = [
            {"id": row["supplier__id"], "name": row["supplier__company_name"], "total": row["total"] or 0}
            for row in top_suppliers
        ]

        from apps.purchases.models import PurchaseItem

        top_purchased_items = list(
            PurchaseItem.objects.filter(organization=org, purchase__in=non_cancelled)
            .values("item__id", "item__name")
            .annotate(total=Sum("line_total"))
            .order_by("-total")[:5]
        )
        top_purchased_items = [
            {"id": row["item__id"], "name": row["item__name"], "total": row["total"] or 0}
            for row in top_purchased_items
        ]

        return Response({
            "today_purchases_total": today_purchases_total,
            "today_purchases_count": today_purchases_count,
            "total_purchases": non_cancelled.count(),
            "purchases_this_month": this_month.exclude(status=PurchaseOrder.CANCELLED).count(),
            "pending_purchases": pending.count(),
            "completed_purchases": completed.count(),
            "purchase_returns": PurchaseReturn.objects.filter(organization=org).count(),
            "total_purchase_value": totals["total_value"] or 0,
            "outstanding_supplier_payable": outstanding_payable,
            "total_return_value": returns_total["total"] or 0,
            "pending_receiving": pending_receiving,
            "payment_status_breakdown": payment_status_breakdown,
            "top_suppliers": top_suppliers,
            "top_purchased_items": top_purchased_items,
            "recent_purchases": PurchaseOrderListSerializer(
                purchases.order_by("-created_at")[:5], many=True, context={"request": request}
            ).data,
        })

    @action(detail=True, methods=["post"])
    def order(self, request, pk=None):
        """DRAFT -> ORDERED. No inventory/balance effect."""
        purchase = self.get_object()
        before = _snapshot(PurchaseOrderDetailSerializer, purchase, request)
        try:
            services.change_purchase_status(purchase=purchase, new_status=PurchaseOrder.ORDERED, user=request.user)
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        _write_audit_log(request, AuditLog.ACTION_UPDATE, "purchase_orders", purchase, PurchaseOrderDetailSerializer, before_value=before)
        return Response(PurchaseOrderDetailSerializer(purchase, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        purchase = self.get_object()
        reason = request.data.get("reason", "")
        before = _snapshot(PurchaseOrderDetailSerializer, purchase, request)
        try:
            services.change_purchase_status(
                purchase=purchase, new_status=PurchaseOrder.CANCELLED, user=request.user, reason=reason
            )
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        _write_audit_log(
            request, AuditLog.ACTION_CANCEL, "purchase_orders", purchase, PurchaseOrderDetailSerializer,
            before_value=before, reason=reason,
        )
        return Response(PurchaseOrderDetailSerializer(purchase, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def receive(self, request, pk=None):
        """Create a Goods Receipt against this purchase — see
        services.create_goods_receipt. Supports partial receiving."""
        purchase = self.get_object()
        input_serializer = GoodsReceiptCreateSerializer(data=request.data, context={"request": request})
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data
        try:
            receipt = services.create_goods_receipt(
                purchase=purchase,
                lines=data["lines"],
                receipt_date=data.get("receipt_date"),
                notes=data.get("notes", ""),
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        _write_audit_log(request, AuditLog.ACTION_ADJUST, "goods_receipts", receipt, GoodsReceiptSerializer)
        return Response(
            GoodsReceiptSerializer(receipt, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["get"], url_path="goods-receipts")
    def goods_receipts(self, request, pk=None):
        purchase = self.get_object()
        receipts = purchase.goods_receipts.prefetch_related("items", "items__purchase_item__item")
        return Response(GoodsReceiptSerializer(receipts, many=True, context={"request": request}).data)

    @action(detail=True, methods=["post"], url_path="create-return")
    def create_return(self, request, pk=None):
        """Create a Purchase Return against this purchase (status
        REQUESTED — no inventory/balance effect yet). See
        services.create_purchase_return and PurchaseReturnViewSet's
        approve/process actions for the rest of the workflow."""
        purchase = self.get_object()
        input_serializer = PurchaseReturnCreateSerializer(data=request.data, context={"request": request})
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data
        try:
            purchase_return = services.create_purchase_return(
                purchase=purchase,
                lines=data["lines"],
                reason=data["reason"],
                return_date=data.get("return_date"),
                notes=data.get("notes", ""),
                deduction_amount=data.get("deduction_amount"),
                transport_charges=data.get("transport_charges"),
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        _write_audit_log(request, AuditLog.ACTION_CREATE, "purchase_returns", purchase_return, PurchaseReturnSerializer, reason=data["reason"])
        return Response(
            PurchaseReturnSerializer(purchase_return, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["get"])
    def returns(self, request, pk=None):
        purchase = self.get_object()
        rets = purchase.returns.prefetch_related("items", "items__purchase_item__item")
        return Response(PurchaseReturnSerializer(rets, many=True, context={"request": request}).data)

    @action(detail=True, methods=["post"], url_path="record-payment")
    def record_payment(self, request, pk=None):
        purchase = self.get_object()
        input_serializer = PurchasePaymentInputSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data
        try:
            payment = services.record_purchase_payment(
                purchase=purchase,
                amount=data["amount"],
                method=data["method"],
                payment_date=data.get("payment_date"),
                reference=data.get("reference", ""),
                notes=data.get("notes", ""),
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        _write_audit_log(request, AuditLog.ACTION_CREATE, "purchase_payments", payment, PurchasePaymentSerializer)
        return Response(
            PurchasePaymentSerializer(payment, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["get"])
    def payments(self, request, pk=None):
        purchase = self.get_object()
        return Response(
            PurchasePaymentSerializer(purchase.payments.all(), many=True, context={"request": request}).data
        )


class GoodsReceiptViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Read-only — GoodsReceipt rows are created exclusively via
    PurchaseOrderViewSet.receive (services.create_goods_receipt), never
    directly, so a receipt can never exist without its matching
    inventory.StockMovement rows.
    """

    queryset = GoodsReceipt.objects.none()
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    pagination_class = StandardResultsPagination
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["receipt_date", "created_at"]
    ordering = ["-created_at"]
    required_permission_code = "purchase.view"

    def get_serializer_class(self):
        return GoodsReceiptSerializer

    def get_queryset(self):
        org = self.request.user.organization
        queryset = GoodsReceipt.objects.filter(organization=org).select_related(
            "purchase", "supplier", "received_by"
        ).prefetch_related("items", "items__purchase_item__item")

        purchase_param = self.request.query_params.get("purchase")
        if purchase_param:
            queryset = queryset.filter(purchase_id=purchase_param)
        return queryset


class PurchaseReturnViewSet(viewsets.ModelViewSet):
    """
    Purchase Returns. `create` is intentionally not exposed here —
    returns are created via PurchaseOrderViewSet.create_return so a
    return can never exist without a valid originating purchase
    reference. This viewset covers list/retrieve plus the
    approve/process/cancel workflow actions.

    Permissions:
    - purchase.view: list/retrieve
    - purchase.return_approve: approve/process/cancel
    """

    queryset = PurchaseReturn.objects.none()
    http_method_names = ["get", "post", "head", "options"]
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    pagination_class = StandardResultsPagination
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["return_date", "created_at", "total_return_amount"]
    ordering = ["-created_at"]

    permission_code_map = {
        "list": "purchase.view",
        "retrieve": "purchase.view",
        "approve": "purchase.return_approve",
        "process": "purchase.return_approve",
        "cancel": "purchase.return_approve",
    }

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

    def get_serializer_class(self):
        return PurchaseReturnSerializer

    def get_queryset(self):
        org = self.request.user.organization
        queryset = PurchaseReturn.objects.filter(organization=org).select_related(
            "purchase", "supplier", "created_by"
        ).prefetch_related("items", "items__purchase_item__item")

        purchase_param = self.request.query_params.get("purchase")
        if purchase_param:
            queryset = queryset.filter(purchase_id=purchase_param)
        status_param = self.request.query_params.get("status")
        if status_param:
            queryset = queryset.filter(status=status_param.upper())
        return queryset

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        purchase_return = self.get_object()
        before = _snapshot(PurchaseReturnSerializer, purchase_return, request)
        try:
            services.approve_purchase_return(purchase_return=purchase_return, user=request.user)
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        _write_audit_log(
            request, AuditLog.ACTION_UPDATE, "purchase_returns", purchase_return, PurchaseReturnSerializer, before_value=before
        )
        return Response(PurchaseReturnSerializer(purchase_return, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def process(self, request, pk=None):
        """APPROVED -> PROCESSED. The only step that decreases inventory
        and the supplier balance — see services.process_purchase_return."""
        purchase_return = self.get_object()
        before = _snapshot(PurchaseReturnSerializer, purchase_return, request)
        try:
            services.process_purchase_return(purchase_return=purchase_return, user=request.user)
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        _write_audit_log(
            request, AuditLog.ACTION_ADJUST, "purchase_returns", purchase_return, PurchaseReturnSerializer, before_value=before
        )
        return Response(PurchaseReturnSerializer(purchase_return, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        purchase_return = self.get_object()
        before = _snapshot(PurchaseReturnSerializer, purchase_return, request)
        try:
            services.cancel_purchase_return(purchase_return=purchase_return, user=request.user)
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        _write_audit_log(
            request, AuditLog.ACTION_CANCEL, "purchase_returns", purchase_return, PurchaseReturnSerializer, before_value=before
        )
        return Response(PurchaseReturnSerializer(purchase_return, context={"request": request}).data)


class SupplierBillViewSet(viewsets.ModelViewSet):
    """
    Original supplier bill/invoice upload — separate from the
    ERP-generated printable invoice (which isn't a stored file at all,
    see SupplierBill's model docstring).

    "Replace" is implemented as: upload a new SupplierBill row, mark the
    previous active one inactive and link it via replaced_by — keeping
    history rather than overwriting, per the module plan's
    auditability rule. "Delete" soft-deletes (deleted_at/deleted_by) —
    the file is de-listed from the UI, not destroyed.

    Permissions: purchase.update covers upload/replace/delete (it's
    part of maintaining the purchase record); purchase.view covers
    list/retrieve.
    """

    queryset = SupplierBill.objects.none()
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    http_method_names = ["get", "post", "delete", "head", "options"]

    permission_code_map = {
        "list": "purchase.view",
        "retrieve": "purchase.view",
        "create": "purchase.update",
        "destroy": "purchase.update",
    }

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

    def get_serializer_class(self):
        return SupplierBillSerializer

    def get_queryset(self):
        org = self.request.user.organization
        queryset = SupplierBill.objects.filter(organization=org, deleted_at__isnull=True).select_related(
            "purchase", "uploaded_by"
        )
        purchase_param = self.request.query_params.get("purchase")
        if purchase_param:
            queryset = queryset.filter(purchase_id=purchase_param)
        return queryset

    def perform_create(self, serializer):
        purchase = serializer.validated_data["purchase"]
        previous_active = SupplierBill.objects.filter(
            purchase=purchase, is_active=True, deleted_at__isnull=True
        ).first()
        new_bill = serializer.save(
            organization=self.request.user.organization,
            uploaded_by=self.request.user,
            original_filename=serializer.validated_data["file"].name,
            is_active=True,
        )
        if previous_active:
            previous_active.is_active = False
            previous_active.replaced_by = new_bill
            previous_active.save(update_fields=["is_active", "replaced_by", "updated_at"])
        _write_audit_log(self.request, AuditLog.ACTION_CREATE, "purchase_supplier_bills", new_bill, SupplierBillSerializer)

    def perform_destroy(self, instance):
        instance.deleted_at = timezone.now()
        instance.deleted_by = self.request.user
        instance.is_active = False
        instance.save(update_fields=["deleted_at", "deleted_by", "is_active", "updated_at"])
        _write_audit_log(self.request, AuditLog.ACTION_CANCEL, "purchase_supplier_bills", instance, SupplierBillSerializer)
