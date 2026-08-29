from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Count, F, Prefetch, Q, Sum
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import require_owner_verification
from apps.accounts.sensitive_actions import (
    ADD_OPENING_STOCK,
    ADJUST_STOCK,
    ISSUE_STOCK,
    RECEIVE_STOCK,
)
from apps.core.pagination import StandardResultsPagination
from apps.core.permissions import HasPermissionCode, IsSameOrganization
from apps.inventory import services
from apps.inventory.models import Item, Stock, StockMovement, StockTransfer
from apps.inventory.serializers import (
    ItemDetailSerializer,
    ItemListSerializer,
    OpeningStockSerializer,
    StockAdjustmentSerializer,
    StockIssueSerializer,
    StockMovementSerializer,
    StockReceiptSerializer,
    StockSerializer,
    StockTransferSerializer,
)


def _translate_django_validation_error(exc):
    """
    apps.inventory.services functions raise django.core.exceptions.
    ValidationError (so they stay usable from plain Python/management
    commands, not just DRF views). DRF doesn't know how to render that
    exception type into a field-level 400 response, so views translate
    it here rather than letting it surface as an unhandled 500.
    """
    if hasattr(exc, "message_dict"):
        return DRFValidationError(exc.message_dict)
    return DRFValidationError({"detail": exc.messages if hasattr(exc, "messages") else str(exc)})


def _opening_stock_target_id(item_id, warehouse_id, quantity, unit_cost):
    """
    Inventory Security update — the canonical string
    apps.accounts.permissions.require_owner_verification binds the
    "Add Opening Stock" Owner-OTP to (see ADD_OPENING_STOCK in
    apps.accounts.sensitive_actions). Built from ALL four fields that
    define the operation, so changing quantity, unit cost, item, or
    warehouse after requesting a code makes the previously-verified
    token stop matching — require_owner_verification rejects it and a
    fresh Owner-OTP is required, exactly like changing the target of a
    single-object action (e.g. deleting a different user) already does
    elsewhere. Quantities are quantized to 2dp first so "100" and
    "100.00" — same value, different string — don't produce two
    different target ids for what's really the same request.
    """
    quantity = Decimal(quantity).quantize(Decimal("0.01"))
    unit_cost = Decimal(unit_cost).quantize(Decimal("0.01"))
    return f"{item_id}:{warehouse_id}:{quantity}:{unit_cost}"


def _stock_movement_target_id(stock_id, **fields):
    """
    Inventory Security update (per user request — Receive/Issue/Adjust
    on an EXISTING Stock row get the same Owner-OTP protection as Add
    Opening Stock, for the same reason: each one directly changes real
    quantity/valuation). Same binding approach as
    _opening_stock_target_id above, generalized to any set of relevant
    fields — Decimal values are quantized to 2dp first, everything else
    (reasons, references) is used as-is. Keys are sorted so the string
    is deterministic regardless of dict ordering.
    """
    parts = [str(stock_id)]
    for key in sorted(fields):
        value = fields[key]
        if isinstance(value, Decimal):
            value = value.quantize(Decimal("0.01"))
        parts.append(f"{key}={value}")
    return ":".join(parts)


class ItemViewSet(viewsets.ModelViewSet):
    """
    Item (product/material master) CRUD.

    Permissions:
    - inventory.view: list/retrieve
    - inventory.create: create
    - inventory.update: update
    - inventory.delete: soft delete / restore
    """

    queryset = Item.objects.none()  # set dynamically in get_queryset
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    pagination_class = StandardResultsPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["item_code", "name", "barcode", "description"]
    ordering_fields = ["name", "item_code", "created_at", "selling_price", "purchase_price"]
    ordering = ["-created_at"]

    permission_code_map = {
        "list": "inventory.view",
        "retrieve": "inventory.view",
        "create": "inventory.create",
        "update": "inventory.update",
        "partial_update": "inventory.update",
        "destroy": "inventory.delete",
        "restore": "inventory.delete",
        "overview": "inventory.view",
    }

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == "list":
            return ItemListSerializer
        return ItemDetailSerializer

    def get_queryset(self):
        org = self.request.user.organization

        queryset = Item.objects.filter(organization=org).select_related(
            "category", "created_by"
        ).prefetch_related(
            Prefetch("stock_records", queryset=Stock.objects.select_related("warehouse"))
        )

        if self.action != "list":
            return queryset.distinct()

        # Archived vs active list, same convention as Suppliers/Customers.
        archived_param = (self.request.query_params.get("archived") or "").lower()
        if archived_param in ("true", "1"):
            queryset = queryset.filter(is_deleted=True)
        else:
            queryset = queryset.filter(is_deleted=False)

        category_param = self.request.query_params.get("category")
        if category_param:
            queryset = queryset.filter(category_id=category_param)

        active_param = self.request.query_params.get("is_active")
        if active_param in ("true", "false"):
            queryset = queryset.filter(is_active=(active_param == "true"))

        warehouse_param = self.request.query_params.get("warehouse")
        if warehouse_param:
            queryset = queryset.filter(stock_records__warehouse_id=warehouse_param)

        # total_quantity_annotated backs ItemListSerializer.get_total_quantity
        # so the list view doesn't run a Python sum per row on top of the
        # prefetch — one annotated query for the whole page instead.
        queryset = queryset.annotate(total_quantity_annotated=Sum("stock_records__quantity"))

        stock_status_param = self.request.query_params.get("stock_status")
        if stock_status_param == "out_of_stock":
            queryset = queryset.filter(
                Q(total_quantity_annotated__isnull=True) | Q(total_quantity_annotated__lte=0)
            )
        elif stock_status_param == "low_stock":
            queryset = queryset.filter(
                total_quantity_annotated__gt=0,
                total_quantity_annotated__lte=F("reorder_level"),
            )
        elif stock_status_param == "in_stock":
            queryset = queryset.filter(total_quantity_annotated__gt=F("reorder_level"))

        return queryset.distinct().order_by("-created_at")

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user, organization=self.request.user.organization)

    def perform_destroy(self, instance):
        """Soft delete instead of hard delete — items may be referenced by
        past stock/movement records once Phase 2 exists, so they must
        never be hard-deleted."""
        instance.soft_delete(user=self.request.user)

    @action(detail=True, methods=["post"])
    def restore(self, request, pk=None):
        item = self.get_object()
        item.is_deleted = False
        item.deleted_at = None
        item.deleted_by = None
        item.save(update_fields=["is_deleted", "deleted_at", "deleted_by", "updated_at"])
        return Response(ItemDetailSerializer(item).data)

    @action(detail=False, methods=["get"])
    def overview(self, request):
        """Inventory Overview stat cards — real aggregates only, no
        placeholder/mock numbers."""
        org = request.user.organization
        active_items = Item.objects.filter(organization=org, is_deleted=False)

        totals = active_items.annotate(
            total_qty=Sum("stock_records__quantity")
        ).aggregate(
            total_items=Count("id", distinct=True),
            low_stock=Count(
                "id",
                filter=Q(stock_records__quantity__gt=0) & Q(stock_records__quantity__lte=F("reorder_level")),
                distinct=True,
            ),
        )

        stock_qs = Stock.objects.filter(organization=org)
        stock_totals = stock_qs.aggregate(
            total_quantity=Sum("quantity"),
            total_value=Sum(F("quantity") * F("average_cost")),
        )

        out_of_stock_item_ids = set(
            active_items.exclude(
                id__in=Stock.objects.filter(organization=org, quantity__gt=0).values("item_id")
            ).values_list("id", flat=True)
        )

        from apps.core.models import Warehouse

        warehouse_count = Warehouse.objects.filter(organization=org, is_active=True).count()

        from django.utils import timezone

        todays_movements = StockMovement.objects.filter(
            organization=org, created_at__date=timezone.localdate()
        ).count()

        # Dashboard donut chart: same Stock rows already summed above for
        # total_stock_quantity, grouped by ITEM (not category) so the
        # chart shows concrete inventory like "Copper", "Aluminium",
        # etc. — the top 5 items by on-hand quantity, with everything
        # else collapsed into a single "Others" slice (6 slices total).
        # Read-only aggregate, no new model/field, no change to any other
        # total on this endpoint.
        item_breakdown = list(
            stock_qs.filter(item__is_deleted=False)
            .values(name=F("item__name"))
            .annotate(quantity=Sum("quantity"))
            .filter(quantity__gt=0)
            .order_by("-quantity")
        )
        for row in item_breakdown:
            row["quantity"] = float(row["quantity"] or 0)

        top_items_breakdown = item_breakdown[:5]
        remaining_items = item_breakdown[5:]
        if remaining_items:
            others_quantity = sum(row["quantity"] for row in remaining_items)
            if others_quantity > 0:
                top_items_breakdown = top_items_breakdown + [{"name": "Others", "quantity": others_quantity}]

        return Response({
            "total_items": totals["total_items"] or 0,
            "total_stock_quantity": float(stock_totals["total_quantity"] or 0),
            "low_stock_items": totals["low_stock"] or 0,
            "out_of_stock_items": len(out_of_stock_item_ids),
            "total_warehouses": warehouse_count,
            "inventory_value": float(stock_totals["total_value"] or 0),
            "todays_stock_movements": todays_movements,
            "top_items_breakdown": top_items_breakdown,
        })


class StockViewSet(viewsets.ModelViewSet):
    """
    Per-(item, warehouse) quantity records.

    Phase 1 only: `create`/`update` here sets opening/manual stock levels
    directly (no movement history exists yet to protect). `destroy` is
    intentionally NOT exposed by default routing usage in the frontend
    for now — removing a Stock row loses the org's only record of a
    warehouse's quantity for that item — but the endpoint exists per
    inventory.manage for administrative correction.

    Permissions:
    - inventory.view: list/retrieve
    - inventory.manage: create/update/delete (single higher-privilege
      code, since direct quantity writes bypass the movement ledger)
    """

    queryset = Stock.objects.none()
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    pagination_class = StandardResultsPagination
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["quantity", "created_at", "updated_at"]
    ordering = ["item__name"]

    permission_code_map = {
        "list": "inventory.view",
        "retrieve": "inventory.view",
        "create": "inventory.manage",
        "update": "inventory.manage",
        "partial_update": "inventory.manage",
        "destroy": "inventory.manage",
        "receive": "inventory.adjust",
        "issue": "inventory.adjust",
        "adjust": "inventory.adjust",
        "add_opening_stock": "inventory.adjust",
    }

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

    def get_serializer_class(self):
        return StockSerializer

    def get_queryset(self):
        org = self.request.user.organization
        queryset = Stock.objects.filter(organization=org).select_related(
            "item", "item__category", "warehouse"
        )

        item_param = self.request.query_params.get("item")
        if item_param:
            queryset = queryset.filter(item_id=item_param)

        warehouse_param = self.request.query_params.get("warehouse")
        if warehouse_param:
            queryset = queryset.filter(warehouse_id=warehouse_param)

        category_param = self.request.query_params.get("category")
        if category_param:
            queryset = queryset.filter(item__category_id=category_param)

        search_param = self.request.query_params.get("search")
        if search_param:
            queryset = queryset.filter(
                Q(item__name__icontains=search_param) | Q(item__item_code__icontains=search_param)
            )

        stock_status_param = self.request.query_params.get("stock_status")
        if stock_status_param == "out_of_stock":
            queryset = queryset.filter(quantity__lte=0)
        elif stock_status_param == "low_stock":
            queryset = queryset.filter(quantity__gt=0, quantity__lte=F("item__reorder_level"))
        elif stock_status_param == "in_stock":
            queryset = queryset.filter(quantity__gt=F("item__reorder_level"))

        return queryset.distinct()

    def perform_create(self, serializer):
        serializer.save(organization=self.request.user.organization)

    @action(detail=True, methods=["post"])
    def receive(self, request, pk=None):
        """
        RECEIPT — increase quantity (purchase/receiving, opening
        balance). See apps.inventory.services.receive_stock.

        Inventory Security update (per user request) — now an
        Owner-OTP-protected sensitive action, the same as Add Opening
        Stock: permission (inventory.adjust) is checked first via
        permission_code_map, then the code goes to the organization's
        Owner, bound to this exact stock row + quantity/cost/reference
        (see _stock_movement_target_id) so editing any of those after
        requesting a code invalidates it.
        """
        stock = self.get_object()
        input_serializer = StockReceiptSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data

        target_id = _stock_movement_target_id(
            stock.id,
            quantity=data["quantity"],
            # unit_cost is now a required field on StockReceiptSerializer,
            # so data["unit_cost"] is always present here.
            unit_cost=data["unit_cost"],
            reference=data.get("reference", ""),
        )
        require_owner_verification(request, RECEIVE_STOCK, target_id)

        try:
            updated_stock, movement = services.receive_stock(
                organization=request.user.organization,
                item=stock.item,
                warehouse=stock.warehouse,
                quantity=data["quantity"],
                unit_cost=data["unit_cost"],
                reference=data.get("reference", ""),
                reason=data.get("reason", ""),
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        return Response(
            {
                "stock": StockSerializer(updated_stock, context={"request": request}).data,
                "movement": StockMovementSerializer(movement).data,
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=["post"], url_path="opening-stock")
    def add_opening_stock(self, request):
        """
        Inventory Security update — the dedicated "Add Opening Stock"
        entry point. Deliberately a SEPARATE action from `receive` above
        (which is left completely untouched, and still serves the
        generic manual "Receive" dialog as well as Purchases' own direct
        calls into apps.inventory.services.receive_stock) — three things
        are different here, all specific to opening stock:

          1. `unit_cost` is REQUIRED (OpeningStockSerializer) — opening
             stock seeds Stock.average_cost from nothing, so an unknown
             cost would silently corrupt valuation/COGS from day one.
          2. Owner-OTP verification is required
             (require_owner_verification), bound to the exact
             (item, warehouse, quantity, unit_cost) combination via
             _opening_stock_target_id — changing any one of those after
             requesting a code invalidates it, same as changing the
             target of any other Owner-OTP-protected action.
          3. `item`/`warehouse` are accepted directly rather than an
             existing Stock row id, since there may be no Stock row yet
             for this pair — apps.inventory.services.receive_stock
             creates one itself if needed (_get_or_create_locked_stock),
             so this stays a single atomic operation exactly like
             `receive` above, with no separate "create the row first"
             step and no second/competing stock-movement or cost system.

        Permission (inventory.adjust) is enforced twice by design: once
        here via permission_code_map/HasPermissionCode — so an
        unauthorized user is rejected before any Owner-OTP is ever
        requested — and again inside OwnerActionRequestView itself
        before it emails the Owner a code. The audit trail for this
        Owner-OTP verification (who requested it, whether it succeeded)
        is recorded automatically by the existing, shared
        OwnerActionVerifyView/OwnerVerificationLog — no separate audit
        logging is added here.
        """
        serializer = OpeningStockSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        item = data["item"]
        warehouse = data["warehouse"]
        quantity = data["quantity"]
        unit_cost = data["unit_cost"]

        target_id = _opening_stock_target_id(item.id, warehouse.id, quantity, unit_cost)
        require_owner_verification(request, ADD_OPENING_STOCK, target_id)

        try:
            updated_stock, movement = services.receive_stock(
                organization=request.user.organization,
                item=item,
                warehouse=warehouse,
                quantity=quantity,
                unit_cost=unit_cost,
                reference=data.get("reference", ""),
                reason=data.get("reason") or "Opening stock",
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)

        return Response(
            {
                "stock": StockSerializer(updated_stock, context={"request": request}).data,
                "movement": StockMovementSerializer(movement).data,
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"])
    def issue(self, request, pk=None):
        """
        ISSUE — decrease quantity (sale/consumption/issue). Rejected
        if it would take quantity below zero. See
        apps.inventory.services.issue_stock.

        Inventory Security update (per user request) — Owner-OTP-
        protected, same reasoning/pattern as `receive` above.
        """
        stock = self.get_object()
        input_serializer = StockIssueSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data

        target_id = _stock_movement_target_id(
            stock.id,
            quantity=data["quantity"],
            reference=data.get("reference", ""),
        )
        require_owner_verification(request, ISSUE_STOCK, target_id)

        try:
            updated_stock, movement = services.issue_stock(
                organization=request.user.organization,
                item=stock.item,
                warehouse=stock.warehouse,
                quantity=data["quantity"],
                reference=data.get("reference", ""),
                reason=data.get("reason", ""),
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        return Response(
            {
                "stock": StockSerializer(updated_stock, context={"request": request}).data,
                "movement": StockMovementSerializer(movement).data,
            },
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=["post"])
    def adjust(self, request, pk=None):
        """
        ADJUSTMENT — set quantity to a physical-count result. Reason
        is required. See apps.inventory.services.adjust_stock.

        Inventory Security update (per user request) — Owner-OTP-
        protected, same reasoning/pattern as `receive`/`issue` above.
        """
        stock = self.get_object()
        input_serializer = StockAdjustmentSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)
        data = input_serializer.validated_data

        target_id = _stock_movement_target_id(
            stock.id,
            counted_quantity=data["counted_quantity"],
            reason=data["reason"],
        )
        require_owner_verification(request, ADJUST_STOCK, target_id)

        try:
            updated_stock, movement = services.adjust_stock(
                organization=request.user.organization,
                item=stock.item,
                warehouse=stock.warehouse,
                counted_quantity=data["counted_quantity"],
                reason=data["reason"],
                reference=data.get("reference", ""),
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        return Response(
            {
                "stock": StockSerializer(updated_stock, context={"request": request}).data,
                "movement": StockMovementSerializer(movement).data,
            },
            status=status.HTTP_201_CREATED,
        )


class StockMovementViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Read-only stock movement ledger.

    Never accepts writes — rows are created exclusively by
    apps.inventory.services, called from StockViewSet's
    receive/issue/adjust actions. Exposing write endpoints here would
    let the frontend fabricate history entries with no matching
    quantity change, which is exactly what Phase 2 is designed to
    prevent.
    """

    queryset = StockMovement.objects.none()
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    pagination_class = StandardResultsPagination
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["created_at", "quantity"]
    ordering = ["-created_at"]
    required_permission_code = "inventory.view"

    def get_serializer_class(self):
        return StockMovementSerializer

    def get_queryset(self):
        org = self.request.user.organization
        queryset = StockMovement.objects.filter(organization=org).select_related(
            "item", "warehouse", "created_by"
        )

        item_param = self.request.query_params.get("item")
        if item_param:
            queryset = queryset.filter(item_id=item_param)

        warehouse_param = self.request.query_params.get("warehouse")
        if warehouse_param:
            queryset = queryset.filter(warehouse_id=warehouse_param)

        movement_type_param = self.request.query_params.get("movement_type")
        if movement_type_param:
            queryset = queryset.filter(movement_type=movement_type_param)

        date_from = self.request.query_params.get("date_from")
        if date_from:
            queryset = queryset.filter(created_at__date__gte=date_from)

        date_to = self.request.query_params.get("date_to")
        if date_to:
            queryset = queryset.filter(created_at__date__lte=date_to)

        return queryset


class StockTransferViewSet(viewsets.ModelViewSet):
    """
    Warehouse-to-warehouse transfer requests (Inventory Phase 3).

    Only DRAFT transfers can be created/edited/deleted through the
    standard CRUD actions — StockTransferSerializer.validate() enforces
    that for update, and destroy() is limited to DRAFT below (deleting
    a Pending/Completed/Cancelled transfer would erase history for no
    reason; cancel it instead). The actual status workflow is driven by
    the submit/complete/cancel actions, which call apps.inventory.
    services so the Stock quantity change (on completion) and the
    status change happen atomically together.

    Permissions: inventory.transfer covers every write action here
    (create/update/destroy/submit/complete/cancel) — it's one workflow,
    not several independent capabilities.
    """

    queryset = StockTransfer.objects.none()
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    pagination_class = StandardResultsPagination
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ["created_at", "quantity", "status"]
    ordering = ["-created_at"]

    permission_code_map = {
        "list": "inventory.view",
        "retrieve": "inventory.view",
        "create": "inventory.transfer",
        "update": "inventory.transfer",
        "partial_update": "inventory.transfer",
        "destroy": "inventory.transfer",
        "submit": "inventory.transfer",
        "complete": "inventory.transfer",
        "cancel": "inventory.transfer",
    }

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

    def get_serializer_class(self):
        return StockTransferSerializer

    def get_queryset(self):
        org = self.request.user.organization
        queryset = StockTransfer.objects.filter(organization=org).select_related(
            "item", "source_warehouse", "destination_warehouse", "created_by",
            "completed_by", "cancelled_by",
        )

        status_param = self.request.query_params.get("status")
        if status_param:
            queryset = queryset.filter(status=status_param.upper())

        item_param = self.request.query_params.get("item")
        if item_param:
            queryset = queryset.filter(item_id=item_param)

        warehouse_param = self.request.query_params.get("warehouse")
        if warehouse_param:
            queryset = queryset.filter(
                Q(source_warehouse_id=warehouse_param) | Q(destination_warehouse_id=warehouse_param)
            )

        return queryset

    def perform_create(self, serializer):
        serializer.save(organization=self.request.user.organization, created_by=self.request.user)

    def perform_destroy(self, instance):
        if instance.status != StockTransfer.DRAFT:
            raise DRFValidationError(
                {"status": "Only a Draft transfer can be deleted. Cancel it instead."}
            )
        instance.delete()

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        """DRAFT -> PENDING."""
        transfer = self.get_object()
        try:
            services.submit_transfer(transfer=transfer, user=request.user)
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        return Response(StockTransferSerializer(transfer, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        """PENDING -> COMPLETED. This is the step that actually moves
        stock — see apps.inventory.services.complete_transfer."""
        transfer = self.get_object()
        try:
            services.complete_transfer(transfer=transfer, user=request.user)
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        return Response(StockTransferSerializer(transfer, context={"request": request}).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        """DRAFT or PENDING -> CANCELLED."""
        transfer = self.get_object()
        try:
            services.cancel_transfer(transfer=transfer, user=request.user)
        except DjangoValidationError as exc:
            raise _translate_django_validation_error(exc)
        return Response(StockTransferSerializer(transfer, context={"request": request}).data)
