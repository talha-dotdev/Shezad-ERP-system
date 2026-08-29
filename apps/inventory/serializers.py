from decimal import Decimal

from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from apps.core.models import Warehouse
from apps.inventory.models import Item, Stock, StockMovement, StockTransfer


class ItemListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for the Items list view — includes the
    aggregate stock figures the list/table needs without requiring a
    second round trip per row (annotated onto the queryset in the
    viewset, see ItemViewSet.get_queryset)."""

    category_name = serializers.CharField(source="category.name", read_only=True)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True)
    total_quantity = serializers.SerializerMethodField()
    stock_status = serializers.SerializerMethodField()

    class Meta:
        model = Item
        fields = [
            "id", "item_code", "name", "category", "category_name", "unit", "measurement_family",
            "purchase_price", "selling_price", "minimum_stock_level",
            "reorder_level", "is_active", "is_deleted", "total_quantity",
            "stock_status", "created_by", "created_by_name",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "item_code", "created_at", "updated_at", "created_by", "is_deleted"]

    def get_total_quantity(self, obj):
        # Populated by ItemViewSet.get_queryset()'s annotate(); fall back
        # to a live sum if this serializer is ever used without it (e.g.
        # from the admin or a shell) so it never silently returns None.
        if hasattr(obj, "total_quantity_annotated"):
            return obj.total_quantity_annotated or 0
        return sum(s.quantity for s in obj.stock_records.all())

    def get_stock_status(self, obj):
        total = self.get_total_quantity(obj)
        if total <= 0:
            return "out_of_stock"
        if total <= obj.reorder_level:
            return "low_stock"
        if obj.maximum_stock_level and total > obj.maximum_stock_level:
            return "over_stock"
        return "in_stock"


class ItemDetailSerializer(serializers.ModelSerializer):
    """
    Full serializer for retrieve/create/update of a single Item.

    Phase 4 addition: `stock_by_warehouse` and `average_cost` are
    read-only, computed from the item's existing Stock rows — added
    here rather than as new endpoints, since the Item Detail page's
    "Stock" and "Pricing" sections just need a fuller view of data the
    API already has (Stock.quantity/reserved_quantity/average_cost per
    warehouse), not new functionality. Recent movement history for the
    detail page's "History" section is deliberately NOT duplicated here
    — the frontend fetches it directly from the existing
    GET /inventory/movements/?item={id} endpoint instead.
    """

    category_name = serializers.CharField(source="category.name", read_only=True)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True)
    total_quantity = serializers.SerializerMethodField()
    stock_status = serializers.SerializerMethodField()
    average_cost = serializers.SerializerMethodField()
    stock_by_warehouse = serializers.SerializerMethodField()
    # Pre-handover fix — Unit-of-Measurement families. Read-only list of
    # every unit the frontend may offer for THIS item (same measurement
    # family as its own `unit`) — e.g. Copper (WEIGHT/kg) returns
    # [kg, ton, gram]. The frontend's Purchase/Sale unit dropdowns should
    # source their options from this instead of hardcoding Item.UNIT_CHOICES,
    # so a family's compatible-unit set only has to be defined once
    # (Item.compatible_units_for_unit).
    compatible_units = serializers.SerializerMethodField()
    # Pre-handover fix — Unit-of-Measurement families ("ITEM EDITING"
    # section). Read-only flag telling the frontend whether changing
    # unit/measurement_family on THIS item would trigger the
    # Owner-verification requirement in validate() below — so the item
    # form can show a warning up front rather than the person only
    # finding out after submitting.
    has_transaction_history = serializers.SerializerMethodField()

    class Meta:
        model = Item
        fields = [
            "id", "item_code", "name", "description", "category", "category_name",
            "unit", "measurement_family", "compatible_units", "has_transaction_history",
            "barcode", "purchase_price", "selling_price", "average_cost",
            "minimum_stock_level", "maximum_stock_level", "reorder_level",
            "is_active", "is_deleted", "total_quantity", "stock_status",
            "stock_by_warehouse",
            "created_by", "created_by_name", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "item_code", "created_at", "updated_at", "created_by", "is_deleted"]

    def get_compatible_units(self, obj):
        return [
            {"value": unit, "label": label}
            for unit, label in Item.UNIT_CHOICES
            if unit in Item.compatible_units_for_unit(obj.unit)
        ]

    def get_has_transaction_history(self, obj):
        # obj.pk is None for the in-progress creation of a brand-new
        # item (this serializer runs its to_representation for that too,
        # via the ViewSet's create() response) — a not-yet-saved item
        # trivially has no history yet.
        return bool(obj.pk) and obj.has_transaction_history()


    def _stock_records(self, obj):
        # select_related is already applied by ItemViewSet.get_queryset's
        # Prefetch (see views.py), so this doesn't add extra queries for
        # the common case (list/retrieve through the viewset); it only
        # falls back to a live query if the serializer is used without
        # that prefetch (e.g. from the admin or a shell).
        return list(obj.stock_records.all())

    def get_total_quantity(self, obj):
        return sum(s.quantity for s in self._stock_records(obj))

    def get_stock_status(self, obj):
        total = self.get_total_quantity(obj)
        if total <= 0:
            return "out_of_stock"
        if total <= obj.reorder_level:
            return "low_stock"
        if obj.maximum_stock_level and total > obj.maximum_stock_level:
            return "over_stock"
        return "in_stock"

    def get_average_cost(self, obj):
        """Weighted average cost across all warehouses:
        sum(quantity * average_cost) / sum(quantity). Zero when there's
        no stock anywhere yet, rather than dividing by zero.

        Pre-handover fix (unit-aware pricing / precision). Deliberately
        returns the FULL-precision Decimal rather than pre-rounding to
        2dp here — this value is the canonical per-base-unit cost basis
        the frontend derives every other unit's equivalent price from
        (module brief: "the backend should NOT replace the original Rs
        120/KG with an approximate rounded value... always calculate
        from the canonical/base-unit cost"). Rounding it to 2dp before
        it even leaves the API would silently discard exactly the
        precision a GRAM-equivalent price needs (Rs 120.15/KG ->
        Rs 0.12015/GRAM requires 5 decimal digits of the original value).
        Display-stage rounding is the frontend's job (formatCurrency /
        formatUnitPrice), applied only when actually rendering a number
        for a person to read.
        """
        records = self._stock_records(obj)
        total_qty = sum(s.quantity for s in records)
        if total_qty <= 0:
            return Decimal("0")
        weighted_value = sum(s.quantity * s.average_cost for s in records)
        return weighted_value / total_qty

    def get_stock_by_warehouse(self, obj):
        rows = []
        for stock in self._stock_records(obj):
            rows.append({
                "stock_id": stock.id,
                "warehouse": stock.warehouse_id,
                "warehouse_name": stock.warehouse.name,
                "quantity": stock.quantity,
                "reserved_quantity": stock.reserved_quantity,
                "available_quantity": stock.available_quantity,
                "average_cost": stock.average_cost,
            })
        return rows

    def validate_maximum_stock_level(self, value):
        minimum = self.initial_data.get("minimum_stock_level")
        if value is not None and minimum is not None:
            try:
                if float(value) < float(minimum):
                    raise serializers.ValidationError(
                        _("Maximum stock level cannot be lower than minimum stock level.")
                    )
            except (TypeError, ValueError):
                pass
        return value

    def validate(self, attrs):
        # Business rule the person asked for explicitly: selling_price
        # must exceed purchase_price — using `.get(field, instance value)`
        # so this still catches the violation on a partial PATCH that
        # only sends one of the two fields (e.g. editing just the selling
        # price after apps.purchases.services.create_goods_receipt has
        # already bumped purchase_price to a new, higher cost — see that
        # function's comment for why receiving itself is never blocked
        # by this, only a subsequent manual price edit is).
        #
        # A price of 0 means "not set yet" (the model's own default) —
        # skipped here so creating an Item before either price is known
        # still works; the check only engages once both are real, priced
        # values.
        purchase_price = attrs.get(
            "purchase_price", getattr(self.instance, "purchase_price", None)
        )
        selling_price = attrs.get(
            "selling_price", getattr(self.instance, "selling_price", None)
        )
        if (
            purchase_price is not None
            and selling_price is not None
            and purchase_price > 0
            and selling_price > 0
            and selling_price <= purchase_price
        ):
            raise serializers.ValidationError(
                {
                    "selling_price": _(
                        "Selling price (Rs %(selling)s) must be greater than the purchase "
                        "price (Rs %(purchase)s)."
                    )
                    % {"selling": selling_price, "purchase": purchase_price}
                }
            )

        # Pre-handover fix — Unit-of-Measurement families.
        new_unit = attrs.get("unit", getattr(self.instance, "unit", None))
        new_family = attrs.get("measurement_family", getattr(self.instance, "measurement_family", None))
        if new_unit is not None and new_family is not None:
            family_of_unit, _factor = Item.UNIT_CONVERSION_FACTORS.get(new_unit, (None, None))
            if family_of_unit != new_family:
                raise serializers.ValidationError(
                    {
                        "unit": _(
                            "%(unit)s does not belong to the %(family)s measurement family."
                        )
                        % {
                            "unit": dict(Item.UNIT_CHOICES).get(new_unit, new_unit),
                            "family": dict(Item.MEASUREMENT_FAMILY_CHOICES).get(new_family, new_family),
                        }
                    }
                )

        # Changing an existing item's `unit` or `measurement_family` once
        # it has any stock/purchase/sale history could silently
        # misinterpret every already-recorded quantity/cost (module
        # brief — "changing the measurement family of an item that
        # already has stock/transactions could corrupt inventory"), so
        # it requires the same Owner-OTP verification already used
        # elsewhere in this ERP for other "this could corrupt financial
        # data" actions (e.g. a below-cost sale — see
        # apps.sales.views.SalesOrderViewSet.confirm) — not a new,
        # separate security mechanism.
        if self.instance is not None:
            unit_changing = "unit" in attrs and attrs["unit"] != self.instance.unit
            family_changing = "measurement_family" in attrs and attrs["measurement_family"] != self.instance.measurement_family
            if (unit_changing or family_changing) and self.instance.has_transaction_history():
                request = self.context.get("request")
                from apps.accounts.permissions import require_owner_verification

                require_owner_verification(
                    request,
                    action_code="item_unit_change",
                    target_id=self.instance.id,
                    context={
                        "item_name": self.instance.name,
                        "current_unit": self.instance.unit,
                        "requested_unit": attrs.get("unit", self.instance.unit),
                    },
                )
        return attrs


class StockSerializer(serializers.ModelSerializer):
    """
    Read serializer for Stock rows, plus create/update for the
    non-quantity fields.

    Phase 2 change: `quantity` is now READ-ONLY here. Per the module
    plan ("Do not allow the frontend to simply modify quantity directly
    without recording why"), the only way to change it is through the
    receive/issue/adjust actions on StockViewSet, which go through
    apps.inventory.services and always write a StockMovement. Creating
    a Stock row via this serializer (POST /inventory/stock/) only
    establishes the (item, warehouse) pairing at zero quantity; call
    .../receive/ afterward to record an opening balance.
    """

    item_name = serializers.CharField(source="item.name", read_only=True)
    item_code = serializers.CharField(source="item.item_code", read_only=True)
    unit = serializers.CharField(source="item.unit", read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    # UI redesign addition (read-only, additive only): exposes two fields
    # that already exist on Item so the Stock table can show Category and
    # Reorder Level like every other module's list view, and so the
    # frontend can compute a stock-health fill ratio itself instead of
    # inventing one. Does not touch quantity/stock_status calculation.
    category_name = serializers.CharField(source="item.category.name", read_only=True, default=None)
    reorder_level = serializers.DecimalField(
        source="item.reorder_level", max_digits=14, decimal_places=2, read_only=True
    )
    available_quantity = serializers.DecimalField(
        max_digits=14, decimal_places=2, read_only=True
    )
    stock_status = serializers.SerializerMethodField()

    class Meta:
        model = Stock
        fields = [
            "id", "item", "item_name", "item_code", "unit", "warehouse",
            "warehouse_name", "category_name", "reorder_level", "quantity", "reserved_quantity",
            "available_quantity", "average_cost", "stock_status",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "quantity", "average_cost", "created_at", "updated_at"]

    def get_stock_status(self, obj):
        if obj.quantity <= 0:
            return "out_of_stock"
        if obj.quantity <= obj.item.reorder_level:
            return "low_stock"
        if obj.item.maximum_stock_level and obj.quantity > obj.item.maximum_stock_level:
            return "over_stock"
        return "in_stock"

    def validate(self, attrs):
        if "quantity" in self.initial_data:
            raise serializers.ValidationError(
                {
                    "quantity": _(
                        "Quantity can't be set directly. Create the stock record, then use "
                        "the receive/issue/adjust endpoints so the change is recorded in "
                        "stock movement history."
                    )
                }
            )

        item = attrs.get("item", getattr(self.instance, "item", None))
        warehouse = attrs.get("warehouse", getattr(self.instance, "warehouse", None))
        request = self.context.get("request")

        if item and request and item.organization_id != request.user.organization_id:
            raise serializers.ValidationError({"item": _("Item does not belong to your organization.")})
        if warehouse and request and warehouse.organization_id != request.user.organization_id:
            raise serializers.ValidationError({"warehouse": _("Warehouse does not belong to your organization.")})

        # Enforce the (item, warehouse) uniqueness at the serializer level
        # too, so a duplicate attempt gets a clean field error instead of
        # an IntegrityError leaking out of the create action.
        if item and warehouse:
            qs = Stock.objects.filter(item=item, warehouse=warehouse)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    _("A stock record for this item at this warehouse already exists.")
                )
        return attrs


class StockReceiptSerializer(serializers.Serializer):
    """
    Input for StockViewSet.receive — see apps.inventory.services.receive_stock.

    unit_cost is REQUIRED (not optional): apps.inventory.services.receive_stock
    only recalculates Stock.average_cost when unit_cost is provided — if it's
    left out, quantity still goes up but average_cost silently goes stale,
    which then throws off every valuation/COGS/report figure built on it.
    Matches OpeningStockSerializer.unit_cost below, which is required for the
    same reason.
    """

    quantity = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0.01"))
    unit_cost = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        min_value=0,
        error_messages={
            "required": _("Unit cost is required when receiving stock."),
            "null": _("Unit cost is required when receiving stock."),
        },
    )
    reference = serializers.CharField(max_length=100, required=False, allow_blank=True)
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="Purchase/Receiving")


class StockIssueSerializer(serializers.Serializer):
    """Input for StockViewSet.issue — see apps.inventory.services.issue_stock."""

    quantity = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0.01"))
    reference = serializers.CharField(max_length=100, required=False, allow_blank=True)
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="Sale/Consumption/Issue")


class StockAdjustmentSerializer(serializers.Serializer):
    """Input for StockViewSet.adjust — see apps.inventory.services.adjust_stock."""

    counted_quantity = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=0)
    reference = serializers.CharField(max_length=100, required=False, allow_blank=True)
    reason = serializers.CharField(max_length=255, help_text=_("Required — e.g. 'Physical count correction'"))


class OpeningStockSerializer(serializers.Serializer):
    """
    Input for StockViewSet.add_opening_stock — the dedicated, Owner-OTP-
    protected "Add Opening Stock" entry point (Inventory Security update).

    Deliberately separate from StockReceiptSerializer above (used by the
    ordinary, un-gated Receive action, and left untouched): unlike a
    regular receipt, `unit_cost` here is REQUIRED, never optional —
    opening stock seeds Stock.average_cost from scratch, and an unknown
    cost there would silently corrupt every valuation/COGS/report number
    built on it afterward. `item`/`warehouse` are accepted directly
    (rather than an existing Stock row id) since the whole point of
    "opening stock" is that a Stock row may not exist yet for this pair —
    the view creates one if needed via apps.inventory.services.receive_stock.
    """

    item = serializers.PrimaryKeyRelatedField(queryset=Item.objects.all())
    warehouse = serializers.PrimaryKeyRelatedField(queryset=Warehouse.objects.all())
    quantity = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        min_value=Decimal("0.01"),
        error_messages={
            "required": _("Opening quantity is required."),
            "null": _("Opening quantity is required."),
        },
    )
    unit_cost = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        min_value=0,
        error_messages={
            "required": _("Unit cost is required when adding opening stock."),
            "null": _("Unit cost is required when adding opening stock."),
        },
    )
    reference = serializers.CharField(max_length=100, required=False, allow_blank=True)
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="Opening stock")

    def validate(self, attrs):
        request = self.context.get("request")
        item = attrs.get("item")
        warehouse = attrs.get("warehouse")
        if item and request and item.organization_id != request.user.organization_id:
            raise serializers.ValidationError({"item": _("Item does not belong to your organization.")})
        if warehouse and request and warehouse.organization_id != request.user.organization_id:
            raise serializers.ValidationError(
                {"warehouse": _("Warehouse does not belong to your organization.")}
            )
        return attrs


class StockMovementSerializer(serializers.ModelSerializer):
    """Read-only ledger entry serializer — StockMovement rows are never
    created/edited through this serializer directly, only via
    apps.inventory.services (see StockMovement's docstring)."""

    item_name = serializers.CharField(source="item.name", read_only=True)
    item_code = serializers.CharField(source="item.item_code", read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True)
    movement_type_display = serializers.CharField(source="get_movement_type_display", read_only=True)

    class Meta:
        model = StockMovement
        fields = [
            "id", "item", "item_name", "item_code", "warehouse", "warehouse_name",
            "movement_type", "movement_type_display", "quantity", "before_quantity",
            "after_quantity", "unit_cost", "reference", "reason", "related_movement",
            "created_by", "created_by_name", "created_at",
        ]
        read_only_fields = fields


class StockTransferSerializer(serializers.ModelSerializer):
    """
    StockTransfer CRUD-ish serializer.

    Only DRAFT transfers are writable via update() — see
    StockTransferViewSet.get_queryset/perform_update — everything else
    (submit/complete/cancel) goes through the dedicated actions on
    StockTransferViewSet, which call apps.inventory.services so status
    transitions and their side effects (the actual stock move, on
    completion) happen in one place. `quantity`/`item`/warehouses are
    editable on create/while still DRAFT; `status` itself is never
    settable through this serializer directly, only via those actions.
    """

    item_name = serializers.CharField(source="item.name", read_only=True)
    item_code = serializers.CharField(source="item.item_code", read_only=True)
    unit = serializers.CharField(source="item.unit", read_only=True)
    source_warehouse_name = serializers.CharField(source="source_warehouse.name", read_only=True)
    destination_warehouse_name = serializers.CharField(source="destination_warehouse.name", read_only=True)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True)
    completed_by_name = serializers.CharField(source="completed_by.full_name", read_only=True)
    cancelled_by_name = serializers.CharField(source="cancelled_by.full_name", read_only=True)

    class Meta:
        model = StockTransfer
        fields = [
            "id", "item", "item_name", "item_code", "unit",
            "source_warehouse", "source_warehouse_name",
            "destination_warehouse", "destination_warehouse_name",
            "quantity", "status", "reference", "reason",
            "out_movement", "in_movement",
            "created_by", "created_by_name",
            "completed_by", "completed_by_name", "completed_at",
            "cancelled_by", "cancelled_by_name", "cancelled_at",
            "created_at", "updated_at",
        ]
        read_only_fields = [
            "id", "status", "out_movement", "in_movement",
            "created_by", "completed_by", "completed_at",
            "cancelled_by", "cancelled_at", "created_at", "updated_at",
        ]

    def validate(self, attrs):
        source = attrs.get("source_warehouse", getattr(self.instance, "source_warehouse", None))
        destination = attrs.get("destination_warehouse", getattr(self.instance, "destination_warehouse", None))
        item = attrs.get("item", getattr(self.instance, "item", None))
        quantity = attrs.get("quantity", getattr(self.instance, "quantity", None))
        request = self.context.get("request")

        if source and destination and source.pk == destination.pk:
            raise serializers.ValidationError(
                {"destination_warehouse": _("Source and destination warehouse must be different.")}
            )
        if request:
            for field_name, obj in (("item", item), ("source_warehouse", source), ("destination_warehouse", destination)):
                if obj and obj.organization_id != request.user.organization_id:
                    raise serializers.ValidationError({field_name: _("Does not belong to your organization.")})
        if quantity is not None and quantity <= 0:
            raise serializers.ValidationError({"quantity": _("Quantity must be greater than zero.")})

        if self.instance and self.instance.status != StockTransfer.DRAFT:
            raise serializers.ValidationError(
                {"status": _("Only a Draft transfer can be edited. Cancel it and create a new one instead.")}
            )
        return attrs
