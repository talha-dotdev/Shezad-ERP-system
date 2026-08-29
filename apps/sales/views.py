import json
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response

from apps.accounts.permissions import RequiresStepUp, require_owner_verification
from apps.accounts.sensitive_actions import BELOW_COST_SALE, EDIT_LOCKED_SALE
from apps.core.branding import resolve_logo_url
from apps.core.models import AuditLog, Warehouse
from apps.core.pagination import StandardResultsPagination
from apps.core.permissions import HasPermissionCode, IsSameOrganization
from apps.core.views import OrgScopedQuerysetMixin

from . import services
from .models import SalesDelivery, SalesDocument, SalesItem, SalesOrder, SalesPayment, SalesReturn, SalesReturnItem
from .serializers import (
    SalesDeliveryCreateSerializer,
    SalesDeliverySerializer,
    SalesDocumentSerializer,
    SalesOrderDetailSerializer,
    SalesOrderListSerializer,
    SalesOrderWriteSerializer,
    SalesPaymentSerializer,
    SalesReturnProcessSerializer,
    SalesReturnRequestSerializer,
    SalesReturnSerializer,
)


def _translate(exc):
    """django.core.exceptions.ValidationError (raised throughout
    services.py, matching apps.inventory.services' own convention) isn't
    directly renderable by DRF — convert it to the DRF flavor so it comes
    back as a normal 400 response instead of a 500."""
    if isinstance(exc, DjangoValidationError):
        detail = exc.message_dict if hasattr(exc, "message_dict") else exc.messages
        return DRFValidationError(detail)
    return exc


def _snapshot(serializer_class, instance):
    """Same JSONRenderer round-trip apps.customers.views._snapshot uses,
    for the same reason: coerces Decimal/UUID into AuditLog's plain-JSON
    JSONField safely."""
    return json.loads(JSONRenderer().render(serializer_class(instance).data))


def _write_audit_log(request, action_type, entity_table, instance, snapshot_serializer, before_value=None, reason=""):
    AuditLog.objects.create(
        organization_id=request.user.organization_id,
        actor=request.user,
        action_type=action_type,
        entity_table=entity_table,
        entity_id=instance.id,
        before_value=before_value,
        after_value=_snapshot(snapshot_serializer, instance),
        reason=reason,
        ip_address=request.META.get("REMOTE_ADDR"),
    )


def _edit_lock_target_id(instance_id, validated_data):
    """
    Per user request — the canonical string
    apps.accounts.permissions.require_owner_verification binds the
    "edit an already-locked (non-Draft) Sale/Purchase" Owner-OTP to.
    Built from the record's id plus a deterministic JSON snapshot of the
    EXACT fields being submitted, so changing the edit (a different
    price, a different note, adding another item, ...) after requesting
    a code makes the previously-verified token stop matching — the same
    "bind to the exact action" principle as every other Owner-OTP action
    in the ERP, just generalized to an arbitrary field set instead of a
    handful of named ones.
    """

    def _default(value):
        if isinstance(value, Decimal):
            return str(value)
        if hasattr(value, "pk"):  # FK model instances (Item, Customer, Warehouse, ...)
            return str(value.pk)
        return str(value)

    canonical = json.dumps(validated_data, sort_keys=True, default=_default)
    return f"{instance_id}:{canonical}"


def _below_cost_sale_target_id(sale_id, below_cost_items):
    """
    Pre-handover fix (Problem 3) — the canonical string
    apps.accounts.permissions.require_owner_verification binds a
    below-cost sale's Owner-OTP to. Built from the sale's id plus every
    flagged line's (item, rate, quantity), sorted so the string is
    deterministic regardless of query ordering — editing any flagged
    item's price or quantity after requesting a code changes this string,
    which makes the previously-issued token stop matching (same
    "bind OTP to the exact action" pattern as
    apps.inventory.views._opening_stock_target_id).
    """
    parts = sorted(
        f"{sales_item.item_id}:{Decimal(sales_item.rate).quantize(Decimal('0.01'))}:"
        f"{Decimal(sales_item.quantity_ordered).quantize(Decimal('0.001'))}"
        for sales_item, _average_cost in below_cost_items
    )
    return f"{sale_id}:" + "|".join(parts)


class SalesOrderViewSet(OrgScopedQuerysetMixin, viewsets.ModelViewSet):
    """
    GET    /api/v1/sales/orders/                 list (search, filter, sort, paginate)
    POST   /api/v1/sales/orders/                  create (Draft)
    GET    /api/v1/sales/orders/{id}/             retrieve
    PUT    /api/v1/sales/orders/{id}/             update (Draft only)
    PATCH  /api/v1/sales/orders/{id}/             partial update (Draft only)
    POST   /api/v1/sales/orders/{id}/confirm/     Draft -> Confirmed
    POST   /api/v1/sales/orders/{id}/cancel/      -> Cancelled
    POST   /api/v1/sales/orders/{id}/complete/    Delivered -> Completed
    GET    /api/v1/sales/orders/{id}/invoice/     printable invoice data

    Query params on list:
      ?search=            matches sale_number / customer name / phone
      ?ordering=          any field in `ordering_fields`
      ?status=            filter by sale status
      ?payment_status=    filter by payment status
      ?customer=          filter by customer id

    No hard delete endpoint — a mistaken sale is Cancelled, not removed
    (module spec Section 13: auditability), matching how
    apps.inventory.StockTransfer / apps.sales.SalesPayment are also only
    ever reversed via a status flag, never deleted.
    """

    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode, RequiresStepUp]
    pagination_class = StandardResultsPagination
    step_up_scope = "sales" if "sales" in settings.STEP_UP_PROTECTED_SCOPES else None
    http_method_names = ["get", "post", "put", "patch", "head", "options"]

    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["sale_number", "customer__name", "customer__phone"]
    ordering_fields = ["sale_date", "sale_number", "grand_total", "amount_due", "created_at"]
    ordering = ["-sale_date", "-created_at"]

    permission_code_map = {
        "list": "sale.view",
        "retrieve": "sale.view",
        "create": "sale.create",
        "update": "sale.update",
        "partial_update": "sale.update",
        "confirm": "sale.confirm",
        "cancel": "sale.cancel",
        "complete": "sale.confirm",
        "invoice": "sale.view",
        "dashboard": "sale.view",
    }

    queryset = SalesOrder.objects.select_related("customer", "warehouse", "created_by")

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

    def get_queryset(self):
        # Chains through OrgScopedQuerysetMixin.get_queryset() (org
        # filtering) -> GenericAPIView.get_queryset() (returns the
        # `queryset` class attribute above) — same pattern as
        # CustomerViewSet.get_queryset. A get_queryset() that doesn't
        # call super() here would silently skip the organization filter
        # entirely, since Python's MRO picks this method over the
        # mixin's once it's overridden.
        queryset = super().get_queryset()
        if self.action != "list":
            queryset = queryset.prefetch_related("items__item")
        return queryset

    def filter_queryset(self, queryset):
        queryset = super().filter_queryset(queryset)
        status_param = self.request.query_params.get("status")
        if status_param:
            queryset = queryset.filter(status=status_param)
        payment_status_param = self.request.query_params.get("payment_status")
        if payment_status_param:
            queryset = queryset.filter(payment_status=payment_status_param)
        customer_param = self.request.query_params.get("customer")
        if customer_param:
            queryset = queryset.filter(customer_id=customer_param)
        return queryset

    def get_serializer_class(self):
        if self.action == "list":
            return SalesOrderListSerializer
        if self.action in ("create", "update", "partial_update"):
            return SalesOrderWriteSerializer
        return SalesOrderDetailSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        sale = serializer.save()
        _write_audit_log(request, AuditLog.ACTION_CREATE, "sales_orders", sale, SalesOrderDetailSerializer)
        return Response(SalesOrderDetailSerializer(sale).data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        """
        Per user request — editing used to be blocked entirely once a
        sale left Draft ("Only a Draft sale can be edited"). Now editing
        is allowed at any non-Cancelled status, but a sale that's
        already Confirmed/Delivered/etc. — i.e. one that's already had
        real business consequences — requires Owner-OTP verification
        first (the same mechanism as every other sensitive action in the
        ERP: permission checked first via permission_code_map/
        HasPermissionCode, code goes to the Owner not this user, bound
        to the exact edit being submitted via _edit_lock_target_id so a
        different edit needs its own fresh approval). A still-Draft sale
        is completely unaffected — no OTP, exactly as before.

        Caveat (documented, not hidden): editing quantities/rates/items
        on a sale whose stock has already been delivered does NOT
        retroactively adjust the StockMovement rows that delivery
        already posted — this fixes the sale's own record, it is not an
        automatic reversal of downstream inventory effects. Treat this
        as "correct a data-entry mistake", not "undo a delivery".
        """
        instance = self.get_object()
        if instance.status == SalesOrder.CANCELLED:
            raise DRFValidationError({"status": "A cancelled sale cannot be edited."})

        before = _snapshot(SalesOrderDetailSerializer, instance)
        serializer = self.get_serializer(instance, data=request.data, partial=kwargs.get("partial", False))
        serializer.is_valid(raise_exception=True)

        if instance.status != SalesOrder.DRAFT:
            target_id = _edit_lock_target_id(instance.id, serializer.validated_data)
            require_owner_verification(request, EDIT_LOCKED_SALE, target_id)

        sale = serializer.save()
        _write_audit_log(
            request, AuditLog.ACTION_UPDATE, "sales_orders", sale, SalesOrderDetailSerializer, before_value=before
        )
        return Response(SalesOrderDetailSerializer(sale).data)

    @action(detail=True, methods=["post"])
    def confirm(self, request, pk=None):
        """
        DRAFT -> CONFIRMED. Pre-handover fix (Problem 3): before actually
        confirming, checks whether any line's selling price (rate) is
        below the item's current applicable inventory average cost at
        this sale's warehouse (services.get_below_cost_items — the
        actual Stock.average_cost, not any purchase price). If so, this
        is a below-cost sale and requires Owner-OTP verification (the
        code goes to the organization's Owner, never this requesting
        user — same require_owner_verification mechanism already used
        for opening stock / user management) BEFORE the sale is allowed
        to confirm. A normal at-or-above-cost sale is completely
        unaffected — no extra step, no OTP.
        """
        sale = self.get_object()
        below_cost_items = services.get_below_cost_items(sale)
        if below_cost_items:
            target_id = _below_cost_sale_target_id(sale.id, below_cost_items)
            require_owner_verification(
                request,
                BELOW_COST_SALE,
                target_id,
                context={
                    "below_cost_items": [
                        {
                            "item_id": str(sales_item.item_id),
                            "item_name": sales_item.item.name,
                            "average_cost": str(average_cost),
                            "selling_price": str(sales_item.rate),
                            "quantity": str(sales_item.quantity_ordered),
                        }
                        for sales_item, average_cost in below_cost_items
                    ]
                },
            )

        try:
            services.confirm_sale(sale=sale, user=request.user)
        except DjangoValidationError as exc:
            raise _translate(exc)
        _write_audit_log(
            request, AuditLog.ACTION_UPDATE, "sales_orders", sale, SalesOrderDetailSerializer, reason="Sale confirmed"
        )
        if below_cost_items:
            # Loss-sale audit (Problem 3, "LOSS SALE AUDIT") — a
            # dedicated entry alongside the ordinary "Sale confirmed" one
            # above, since the below-cost detail (which items, at what
            # cost vs price) isn't otherwise visible in the sale's own
            # snapshot. Never records the actual OTP — only that
            # Owner-OTP verification succeeded (which, by this point,
            # require_owner_verification has already guaranteed; the
            # generic per-attempt success/failure log itself lives in
            # apps.accounts.models.OwnerVerificationLog).
            AuditLog.objects.create(
                organization_id=request.user.organization_id,
                actor=request.user,
                action_type=AuditLog.ACTION_UPDATE,
                entity_table="sales_orders",
                entity_id=sale.id,
                after_value={
                    "action": "BELOW_COST_SALE_APPROVED",
                    "security": "OWNER_OTP_VERIFIED",
                    "items": [
                        {
                            "item_id": str(sales_item.item_id),
                            "item_name": sales_item.item.name,
                            "average_cost": str(average_cost),
                            "selling_price": str(sales_item.rate),
                            "quantity": str(sales_item.quantity_ordered),
                        }
                        for sales_item, average_cost in below_cost_items
                    ],
                },
                reason="Below-cost sale approved via Owner OTP",
            )
        return Response(SalesOrderDetailSerializer(sale).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        sale = self.get_object()
        reason = request.data.get("reason", "")
        try:
            services.cancel_sale(sale=sale, reason=reason, user=request.user)
        except DjangoValidationError as exc:
            raise _translate(exc)
        _write_audit_log(
            request, AuditLog.ACTION_CANCEL, "sales_orders", sale, SalesOrderDetailSerializer, reason=reason
        )
        return Response(SalesOrderDetailSerializer(sale).data)

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        sale = self.get_object()
        try:
            services.mark_completed(sale=sale, user=request.user)
        except DjangoValidationError as exc:
            raise _translate(exc)
        _write_audit_log(
            request, AuditLog.ACTION_UPDATE, "sales_orders", sale, SalesOrderDetailSerializer, reason="Sale completed"
        )
        return Response(SalesOrderDetailSerializer(sale).data)

    @action(detail=True, methods=["get"])
    def invoice(self, request, pk=None):
        """
        Printable-invoice data (module spec Section 11) — the frontend
        renders this into the actual print/PDF layout; this endpoint just
        assembles the data (company info, customer info, line items,
        totals) rather than generating a file, matching how apps.core's
        Organization already holds the company profile fields the
        frontend needs.
        """
        sale = self.get_object()
        organization = sale.organization
        data = {
            "company": {
                "name": organization.name,
                "logo_url": resolve_logo_url(organization, request),
                "address": getattr(organization, "address", ""),
                "phone": getattr(organization, "phone", ""),
            },
            "sale": SalesOrderDetailSerializer(sale).data,
        }
        return Response(data)

    @action(detail=False, methods=["get"])
    def dashboard(self, request):
        """
        Sales Dashboard stat cards (module spec Section 18 — dashboard
        integration points) — real aggregates only, no placeholder/mock
        numbers, same discipline as apps.inventory's own `overview`
        action. Deliberately excludes CANCELLED sales from every total
        below (a cancelled sale isn't real revenue or an open balance).
        """
        org = request.user.organization
        today = timezone.localdate()
        month_start = today.replace(day=1)

        live_sales = SalesOrder.objects.filter(organization=org).exclude(status=SalesOrder.CANCELLED)

        today_totals = live_sales.filter(sale_date=today).aggregate(total=Sum("grand_total"), count=Count("id"))
        month_totals = live_sales.filter(sale_date__gte=month_start).aggregate(
            total=Sum("grand_total"), count=Count("id")
        )
        all_time_totals = live_sales.aggregate(total=Sum("grand_total"), count=Count("id"))
        outstanding = live_sales.aggregate(total=Sum("amount_due"))

        payment_status_counts = dict(
            live_sales.values_list("payment_status").annotate(count=Count("id")).order_by()
        )

        processed_returns = SalesReturnItem.objects.filter(
            organization=org, sales_return__status=SalesReturn.PROCESSED
        ).select_related("sales_item")
        returns_value = sum(
            (ri.quantity_returned * ri.sales_item.rate for ri in processed_returns), Decimal("0")
        )
        returns_count = SalesReturn.objects.filter(organization=org).exclude(status=SalesReturn.CANCELLED).count()

        top_customers = list(
            live_sales.filter(customer__isnull=False)
            .values("customer_id", "customer__name")
            .annotate(total=Sum("grand_total"), count=Count("id"))
            .order_by("-total")[:5]
        )
        top_items = list(
            SalesItem.objects.filter(organization=org, sale__in=live_sales)
            .values("item_id", "item__name")
            .annotate(total_quantity=Sum("quantity_ordered"), total_revenue=Sum("line_total"))
            .order_by("-total_revenue")[:5]
        )

        return Response(
            {
                "today_sales_total": today_totals["total"] or 0,
                "today_sales_count": today_totals["count"] or 0,
                "month_sales_total": month_totals["total"] or 0,
                "month_sales_count": month_totals["count"] or 0,
                "total_sales_all_time": all_time_totals["total"] or 0,
                "total_sales_count": all_time_totals["count"] or 0,
                "outstanding_balance": outstanding["total"] or 0,
                "payment_status_breakdown": {
                    "unpaid": payment_status_counts.get(SalesOrder.UNPAID, 0),
                    "partially_paid": payment_status_counts.get(SalesOrder.PARTIALLY_PAID, 0),
                    "paid": payment_status_counts.get(SalesOrder.PAID, 0),
                    "overdue": payment_status_counts.get(SalesOrder.OVERDUE, 0),
                    "returned": payment_status_counts.get(SalesOrder.RETURNED, 0),
                },
                "total_returns_count": returns_count,
                "total_returns_value": returns_value,
                "top_customers": [
                    {"customer_id": c["customer_id"], "name": c["customer__name"], "total": c["total"], "count": c["count"]}
                    for c in top_customers
                ],
                "top_items": [
                    {
                        "item_id": i["item_id"],
                        "name": i["item__name"],
                        "total_quantity": i["total_quantity"],
                        "total_revenue": i["total_revenue"],
                    }
                    for i in top_items
                ],
            }
        )

    def perform_destroy(self, instance):
        raise DRFValidationError(
            {"detail": "Sales orders cannot be deleted. Cancel the sale instead."}
        )


class SalesDeliveryViewSet(OrgScopedQuerysetMixin, viewsets.ModelViewSet):
    """
    GET  /api/v1/sales/deliveries/?sale={id}   list deliveries for a sale
    POST /api/v1/sales/deliveries/             create a delivery

    Creation payload: {"sale": "<uuid>", "warehouse": "<uuid, optional>",
    "delivery_date": "...", "delivery_notes": "...",
    "items": [{"sales_item": "<uuid>", "quantity": "10"}]}
    """

    serializer_class = SalesDeliverySerializer
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    pagination_class = StandardResultsPagination
    http_method_names = ["get", "post", "head", "options"]

    permission_code_map = {
        "list": "sale.view",
        "retrieve": "sale.view",
        "create": "sale.deliver",
    }

    queryset = SalesDelivery.objects.select_related("sale", "warehouse", "delivered_by").prefetch_related(
        "delivery_items__sales_item__item"
    )

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

    def get_queryset(self):
        queryset = super().get_queryset()
        sale_id = self.request.query_params.get("sale")
        if sale_id:
            queryset = queryset.filter(sale_id=sale_id)
        return queryset

    def create(self, request, *args, **kwargs):
        sale_id = request.data.get("sale")
        if not sale_id:
            raise DRFValidationError({"sale": "This field is required."})
        sale = get_object_or_404(SalesOrder, pk=sale_id, organization_id=request.user.organization_id)

        input_serializer = SalesDeliveryCreateSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        payload = input_serializer.validated_data

        warehouse_id = payload.get("warehouse")
        warehouse = (
            get_object_or_404(Warehouse, pk=warehouse_id, organization_id=request.user.organization_id)
            if warehouse_id
            else sale.warehouse
        )

        line_items = []
        for line in payload["items"]:
            sales_item = get_object_or_404(SalesItem, pk=line["sales_item"].pk, sale=sale)
            line_items.append({"sales_item": sales_item, "quantity": line["quantity"]})

        try:
            delivery = services.record_delivery(
                sale=sale,
                warehouse=warehouse,
                line_items=line_items,
                delivery_date=payload.get("delivery_date"),
                delivery_notes=payload.get("delivery_notes", ""),
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise _translate(exc)

        _write_audit_log(
            request, AuditLog.ACTION_ADJUST, "sales_deliveries", delivery, SalesDeliverySerializer,
            reason=f"Delivery {delivery.delivery_number} recorded for {sale.sale_number}",
        )
        return Response(SalesDeliverySerializer(delivery).data, status=status.HTTP_201_CREATED)


class SalesReturnViewSet(OrgScopedQuerysetMixin, viewsets.ModelViewSet):
    """
    GET  /api/v1/sales/returns/?sale={id}       list returns (optionally for a sale)
    POST /api/v1/sales/returns/                 request a return
    POST /api/v1/sales/returns/{id}/approve/     Requested -> Approved
    POST /api/v1/sales/returns/{id}/process/     Approved -> Processed (only step that touches stock)
    POST /api/v1/sales/returns/{id}/cancel/      Requested/Approved -> Cancelled
    """

    serializer_class = SalesReturnSerializer
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    pagination_class = StandardResultsPagination
    http_method_names = ["get", "post", "head", "options"]

    permission_code_map = {
        "list": "sale.view",
        "retrieve": "sale.view",
        "create": "sale.return",
        "approve": "sale.return",
        "process": "sale.return",
        "cancel": "sale.return",
    }

    queryset = SalesReturn.objects.select_related("sale", "customer", "created_by").prefetch_related("items__item")

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

    def get_queryset(self):
        queryset = super().get_queryset()
        sale_id = self.request.query_params.get("sale")
        if sale_id:
            queryset = queryset.filter(sale_id=sale_id)
        status_param = self.request.query_params.get("status")
        if status_param:
            queryset = queryset.filter(status=status_param)
        return queryset

    def create(self, request, *args, **kwargs):
        sale_id = request.data.get("sale")
        if not sale_id:
            raise DRFValidationError({"sale": "This field is required."})
        sale = get_object_or_404(SalesOrder, pk=sale_id, organization_id=request.user.organization_id)

        input_serializer = SalesReturnRequestSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        payload = input_serializer.validated_data

        line_items = []
        for line in payload["items"]:
            sales_item = get_object_or_404(SalesItem, pk=line["sales_item"].pk, sale=sale)
            line_items.append(
                {
                    "sales_item": sales_item,
                    "quantity": line["quantity"],
                    "condition": line.get("condition"),
                    "notes": line.get("notes", ""),
                }
            )

        try:
            sales_return = services.request_return(
                sale=sale,
                line_items=line_items,
                return_date=payload.get("return_date"),
                reason=payload.get("reason", ""),
                condition=payload.get("condition"),
                notes=payload.get("notes", ""),
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise _translate(exc)

        _write_audit_log(
            request, AuditLog.ACTION_CREATE, "sales_returns", sales_return, SalesReturnSerializer,
            reason=f"Return requested against {sale.sale_number}",
        )
        return Response(SalesReturnSerializer(sales_return).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        sales_return = self.get_object()
        try:
            services.approve_return(sales_return=sales_return, user=request.user)
        except DjangoValidationError as exc:
            raise _translate(exc)
        _write_audit_log(
            request, AuditLog.ACTION_UPDATE, "sales_returns", sales_return, SalesReturnSerializer,
            reason="Return approved",
        )
        return Response(SalesReturnSerializer(sales_return).data)

    @action(detail=True, methods=["post"])
    def process(self, request, pk=None):
        sales_return = self.get_object()
        input_serializer = SalesReturnProcessSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        payload = input_serializer.validated_data
        warehouse_id = payload.get("warehouse")
        warehouse = (
            get_object_or_404(Warehouse, pk=warehouse_id, organization_id=request.user.organization_id)
            if warehouse_id
            else sales_return.sale.warehouse
        )
        try:
            services.process_sales_return(
                sales_return=sales_return,
                warehouse=warehouse,
                refund_amount=payload.get("refund_amount"),
                refund_method=payload.get("refund_method", SalesPayment.CASH),
                deduction_amount=payload.get("deduction_amount"),
                deduction_notes=payload.get("deduction_notes", ""),
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise _translate(exc)
        refund_note = f", refund {payload['refund_amount']}" if payload.get("refund_amount") else ", no cash refund"
        _write_audit_log(
            request, AuditLog.ACTION_ADJUST, "sales_returns", sales_return, SalesReturnSerializer,
            reason=f"Return {sales_return.return_number} processed back into stock{refund_note}",
        )
        return Response(SalesReturnSerializer(sales_return).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        sales_return = self.get_object()
        reason = request.data.get("reason", "")
        try:
            services.cancel_return(sales_return=sales_return, reason=reason, user=request.user)
        except DjangoValidationError as exc:
            raise _translate(exc)
        _write_audit_log(
            request, AuditLog.ACTION_CANCEL, "sales_returns", sales_return, SalesReturnSerializer, reason=reason
        )
        return Response(SalesReturnSerializer(sales_return).data)


class SalesPaymentViewSet(OrgScopedQuerysetMixin, viewsets.ModelViewSet):
    """
    GET  /api/v1/sales/payments/?sale={id}    list payments (optionally for a sale)
    POST /api/v1/sales/payments/              record a payment
    POST /api/v1/sales/payments/{id}/cancel/  reverse a mis-recorded payment
    """

    serializer_class = SalesPaymentSerializer
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    pagination_class = StandardResultsPagination
    http_method_names = ["get", "post", "head", "options"]

    permission_code_map = {
        "list": "sale.view",
        "retrieve": "sale.view",
        "create": "sale.payment",
        "cancel": "sale.payment",
    }

    queryset = SalesPayment.objects.select_related("sale", "recorded_by", "cancelled_by")

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

    def get_queryset(self):
        queryset = super().get_queryset()
        sale_id = self.request.query_params.get("sale")
        if sale_id:
            queryset = queryset.filter(sale_id=sale_id)
        return queryset.order_by("-payment_date", "-created_at")

    def create(self, request, *args, **kwargs):
        sale_id = request.data.get("sale")
        if not sale_id:
            raise DRFValidationError({"sale": "This field is required."})
        sale = get_object_or_404(SalesOrder, pk=sale_id, organization_id=request.user.organization_id)

        serializer = SalesPaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data

        try:
            payment = services.record_payment(
                sale=sale,
                amount=payload["amount"],
                payment_method=payload.get("payment_method", SalesPayment.CASH),
                payment_date=payload.get("payment_date"),
                reference_number=payload.get("reference_number", ""),
                notes=payload.get("notes", ""),
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise _translate(exc)

        _write_audit_log(
            request, AuditLog.ACTION_CREATE, "sales_payments", payment, SalesPaymentSerializer,
            reason=f"Payment of {payment.amount} recorded against {sale.sale_number}",
        )
        return Response(SalesPaymentSerializer(payment).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        payment = self.get_object()
        reason = request.data.get("reason", "")
        try:
            services.cancel_payment(payment=payment, reason=reason, user=request.user)
        except DjangoValidationError as exc:
            raise _translate(exc)
        _write_audit_log(
            request, AuditLog.ACTION_CANCEL, "sales_payments", payment, SalesPaymentSerializer, reason=reason
        )
        return Response(SalesPaymentSerializer(payment).data)


class SalesDocumentViewSet(OrgScopedQuerysetMixin, viewsets.ModelViewSet):
    """
    GET    /api/v1/sales/documents/?sale={id}   list uploaded customer documents for a sale
    POST   /api/v1/sales/documents/             upload one
    DELETE /api/v1/sales/documents/{id}/        remove it

    Distinct from the ERP-generated invoice (`SalesOrderViewSet.invoice`)
    — module spec Section 12: this is the customer's own paperwork.
    """

    serializer_class = SalesDocumentSerializer
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    pagination_class = StandardResultsPagination
    http_method_names = ["get", "post", "delete", "head", "options"]

    permission_code_map = {
        "list": "sale.view",
        "retrieve": "sale.view",
        "create": "sale.update",
        "destroy": "sale.update",
    }

    queryset = SalesDocument.objects.select_related("sale", "uploaded_by")

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

    def get_queryset(self):
        queryset = super().get_queryset()
        sale_id = self.request.query_params.get("sale")
        if sale_id:
            queryset = queryset.filter(sale_id=sale_id)
        return queryset

    def perform_create(self, serializer):
        sale_id = self.request.data.get("sale")
        sale = get_object_or_404(SalesOrder, pk=sale_id, organization_id=self.request.user.organization_id)

        # sales_return is a plain writable PK field (its default queryset
        # isn't org-scoped), so it's re-validated here the same way
        # `sale` is — otherwise a client could link a document to
        # another organization's return.
        sales_return_id = self.request.data.get("sales_return")
        sales_return = None
        if sales_return_id:
            sales_return = get_object_or_404(
                SalesReturn, pk=sales_return_id, organization_id=self.request.user.organization_id, sale=sale
            )

        document = serializer.save(
            organization=self.request.user.organization,
            sale=sale,
            sales_return=sales_return,
            uploaded_by=self.request.user,
        )
        _write_audit_log(
            self.request, AuditLog.ACTION_CREATE, "sales_documents", document, SalesDocumentSerializer,
            reason="Customer document uploaded",
        )
