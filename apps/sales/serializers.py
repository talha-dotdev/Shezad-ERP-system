from decimal import Decimal

from django.db.models import Sum
from rest_framework import serializers

from apps.inventory.models import Item

from .models import (
    SalesDelivery,
    SalesDeliveryItem,
    SalesDocument,
    SalesItem,
    SalesOrder,
    SalesPayment,
    SalesReturn,
    SalesReturnItem,
)

# ---------------------------------------------------------------------------
# Small read-only embeds — same purpose as customers.serializers'
# CreatedBySerializer: avoid pulling in a full nested serializer (and its
# own queries) just to show a name/label.
# ---------------------------------------------------------------------------


class _UserEmbedSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    full_name = serializers.CharField()


class _ItemEmbedSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    item_code = serializers.CharField()
    name = serializers.CharField()
    unit = serializers.CharField()


class _CustomerEmbedSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    customer_code = serializers.CharField()
    name = serializers.CharField()
    phone = serializers.CharField()


# ---------------------------------------------------------------------------
# Sales Items
# ---------------------------------------------------------------------------


class SalesItemSerializer(serializers.ModelSerializer):
    """Read shape for a sale's line items — used embedded in
    SalesOrderDetailSerializer. line_total/delivered_quantity/
    returned_quantity are always server-computed, never client input."""

    item = _ItemEmbedSerializer(read_only=True)
    remaining_to_deliver = serializers.DecimalField(max_digits=14, decimal_places=3, read_only=True)
    remaining_to_return = serializers.DecimalField(max_digits=14, decimal_places=3, read_only=True)

    class Meta:
        model = SalesItem
        fields = [
            "id", "item", "unit", "quantity_ordered", "rate", "discount", "tax",
            "line_total", "delivered_quantity", "returned_quantity",
            "remaining_to_deliver", "remaining_to_return",
        ]
        read_only_fields = ["id", "line_total", "delivered_quantity", "returned_quantity"]


class SalesItemInputSerializer(serializers.Serializer):
    """Write shape for one line when creating/updating a Draft sale's
    items — deliberately a plain Serializer, not a ModelSerializer,
    since it never touches quantity_ordered's uniqueness/PK machinery
    and line_total is always computed, never accepted from the client."""

    item = serializers.PrimaryKeyRelatedField(queryset=Item.objects.filter(is_deleted=False))
    # Selectable independently of the Item's own default unit (module
    # spec Section 3/17) — e.g. an item stocked in kg can still be sold
    # by the ton on a given sale. apps.sales.services.convert_to_item_unit
    # converts back to the Item's stock unit at the moment stock actually
    # moves (delivery/return); until then everything on this SalesItem
    # stays consistently denominated in whichever unit was picked here.
    unit = serializers.ChoiceField(choices=Item.UNIT_CHOICES, required=False)
    quantity_ordered = serializers.DecimalField(max_digits=14, decimal_places=3, min_value=Decimal("0.001"))
    rate = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0"))
    discount = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0"), default=Decimal("0"))
    tax = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0"), default=Decimal("0"))

    def validate(self, attrs):
        # Pre-handover fix — Unit-of-Measurement families. Only relevant
        # when the client actually sent a `unit` (if omitted, _create_item
        # below defaults it to item.unit itself, which is trivially
        # always compatible). Rejects the line right here, at
        # creation/edit time — matching the module brief's "TEST 8 —
        # INVALID SALE" expectation (e.g. Cable + LITRE rejected).
        unit = attrs.get("unit")
        item = attrs.get("item")
        if unit and item is not None:
            from django.core.exceptions import ValidationError as DjangoValidationError

            from apps.inventory import services as inventory_services

            try:
                inventory_services.validate_unit_for_item(item, unit)
            except DjangoValidationError as exc:
                raise serializers.ValidationError(exc.message_dict if hasattr(exc, "message_dict") else {"unit": exc.messages})
        return attrs


# ---------------------------------------------------------------------------
# Sales Order
# ---------------------------------------------------------------------------


class SalesOrderListSerializer(serializers.ModelSerializer):
    """Lighter shape for the list/table view — module spec Section 17
    ("Sales List") field set."""

    customer_name = serializers.SerializerMethodField()
    has_returns = serializers.BooleanField(read_only=True)

    class Meta:
        model = SalesOrder
        fields = [
            "id", "sale_number", "customer", "customer_name", "sale_date",
            "grand_total", "amount_paid", "amount_due", "payment_status",
            "status", "has_returns", "created_at",
        ]
        read_only_fields = fields

    def get_customer_name(self, obj):
        # A dotted `source="customer.name"` field would silently vanish
        # from the response for a walk-in sale (customer is None) rather
        # than erroring or falling back — this always returns something
        # displayable.
        return obj.customer_display_name


class SalesOrderDetailSerializer(serializers.ModelSerializer):
    """Full read shape — module spec Section 17 ("Sale Detail"): items,
    delivery progress (via items' own delivered_quantity), payment
    history, balance, returns."""

    customer = _CustomerEmbedSerializer(read_only=True)
    customer_name = serializers.SerializerMethodField()
    created_by = _UserEmbedSerializer(read_only=True)
    confirmed_by = _UserEmbedSerializer(read_only=True)
    cancelled_by = _UserEmbedSerializer(read_only=True)
    items = SalesItemSerializer(many=True, read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    has_returns = serializers.BooleanField(read_only=True)

    class Meta:
        model = SalesOrder
        fields = [
            "id", "sale_number", "customer", "customer_name",
            "walk_in_customer_name", "walk_in_customer_phone",
            "warehouse", "warehouse_name", "sale_date",
            "status", "payment_status", "payment_terms", "due_date", "has_returns",
            "subtotal", "discount", "tax", "transport_charges", "other_charges",
            "grand_total", "amount_paid", "amount_due",
            "notes", "internal_remarks", "items",
            "created_by", "confirmed_by", "confirmed_at", "cancelled_by", "cancelled_at",
            "cancel_reason", "created_at", "updated_at",
        ]
        read_only_fields = [
            "id", "sale_number", "status", "payment_status", "has_returns",
            "subtotal", "grand_total", "amount_paid", "amount_due",
            "created_by", "confirmed_by", "confirmed_at", "cancelled_by", "cancelled_at",
            "cancel_reason", "created_at", "updated_at",
        ]

    def get_customer_name(self, obj):
        return obj.customer_display_name


class SalesOrderWriteSerializer(serializers.ModelSerializer):
    """
    Create/update shape. Only reachable while the sale is still DRAFT
    (enforced in the view, not here — same "editing only while Draft"
    rule module spec Section 17's "Edit Sale" describes). `items` fully
    replaces the sale's existing line items on update, inside one
    transaction — simpler and safer than diffing individual line PKs for
    a document that is, by definition, not yet confirmed.
    """

    items = SalesItemInputSerializer(many=True, write_only=True)

    class Meta:
        model = SalesOrder
        fields = [
            "id", "customer", "walk_in_customer_name", "walk_in_customer_phone",
            "warehouse", "sale_date", "payment_terms", "due_date",
            "discount", "tax", "transport_charges", "other_charges",
            "notes", "internal_remarks", "items",
        ]
        read_only_fields = ["id"]

    def validate_customer(self, customer):
        if customer is None:
            return customer
        request = self.context["request"]
        if customer.organization_id != request.user.organization_id:
            raise serializers.ValidationError("Customer not found.")
        if customer.is_deleted:
            raise serializers.ValidationError("This customer has been archived.")
        return customer

    def validate_warehouse(self, warehouse):
        request = self.context["request"]
        if warehouse.organization_id != request.user.organization_id:
            raise serializers.ValidationError("Warehouse not found.")
        return warehouse

    def validate_items(self, items):
        if not items:
            raise serializers.ValidationError("A sale must have at least one item.")
        return items

    def validate(self, attrs):
        """Exactly one of {customer} or {walk_in_customer_name} must be
        set (module spec addendum — walk-in sales). Partial updates only
        check this when either side of the pair is actually present in
        the payload, so PATCHing an unrelated field on an existing sale
        doesn't require re-submitting the customer/walk-in choice."""
        customer = attrs.get("customer", getattr(self.instance, "customer", None) if self.instance else None)
        walk_in_name = attrs.get(
            "walk_in_customer_name",
            getattr(self.instance, "walk_in_customer_name", "") if self.instance else "",
        )
        if customer and walk_in_name:
            raise serializers.ValidationError(
                {"customer": "Choose either a registered customer or a walk-in name, not both."}
            )
        if not customer and not walk_in_name:
            raise serializers.ValidationError(
                {"customer": "Select a customer, or enter a walk-in customer name."}
            )
        return attrs

    def _line_total(self, line):
        gross = line["quantity_ordered"] * line["rate"]
        return gross - line["discount"] + line["tax"]

    def _create_item(self, sale, line):
        item = line["item"]
        SalesItem.objects.create(
            organization=sale.organization,
            sale=sale,
            item=item,
            unit=line.get("unit") or item.unit,
            quantity_ordered=line["quantity_ordered"],
            rate=line["rate"],
            discount=line["discount"],
            tax=line["tax"],
            line_total=self._line_total(line),
        )

    def create(self, validated_data):
        from django.db import transaction

        from .services import recalculate_sale_totals

        items_data = validated_data.pop("items")
        request = self.context["request"]

        with transaction.atomic():
            sale = SalesOrder.objects.create(
                organization=request.user.organization,
                created_by=request.user,
                **validated_data,
            )
            for line in items_data:
                self._create_item(sale, line)
            recalculate_sale_totals(sale)
        return sale

    def update(self, instance, validated_data):
        from django.db import transaction

        from .services import recalculate_sale_totals

        items_data = validated_data.pop("items", None)

        with transaction.atomic():
            for field, value in validated_data.items():
                setattr(instance, field, value)
            instance.save()

            if items_data is not None:
                instance.items.all().delete()
                for line in items_data:
                    self._create_item(instance, line)
            recalculate_sale_totals(instance)
        return instance


# ---------------------------------------------------------------------------
# Deliveries
# ---------------------------------------------------------------------------


class SalesDeliveryItemSerializer(serializers.ModelSerializer):
    item_name = serializers.CharField(source="sales_item.item.name", read_only=True)

    class Meta:
        model = SalesDeliveryItem
        fields = ["id", "sales_item", "item_name", "quantity_delivered"]
        read_only_fields = ["id"]


class SalesDeliverySerializer(serializers.ModelSerializer):
    """Read shape for a delivery, with its per-line quantities."""

    delivery_items = SalesDeliveryItemSerializer(many=True, read_only=True)
    delivered_by = _UserEmbedSerializer(read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)

    class Meta:
        model = SalesDelivery
        fields = [
            "id", "delivery_number", "sale", "warehouse", "warehouse_name",
            "delivery_date", "delivered_by", "delivery_notes",
            "delivery_items", "created_at",
        ]
        read_only_fields = ["id", "delivery_number", "delivered_by", "created_at"]


class SalesDeliveryLineInputSerializer(serializers.Serializer):
    sales_item = serializers.PrimaryKeyRelatedField(queryset=SalesItem.objects.all())
    quantity = serializers.DecimalField(max_digits=14, decimal_places=3, min_value=Decimal("0.001"))


class SalesDeliveryCreateSerializer(serializers.Serializer):
    """
    Write shape for POST-ing a new delivery. `sale` and `warehouse` are
    resolved/validated in the view (warehouse defaults to the sale's own
    warehouse if omitted) — the actual work happens in
    apps.sales.services.record_delivery, called by the view, not here.
    """

    warehouse = serializers.UUIDField(required=False)
    delivery_date = serializers.DateField(required=False)
    delivery_notes = serializers.CharField(required=False, allow_blank=True, default="")
    items = SalesDeliveryLineInputSerializer(many=True)

    def validate_items(self, items):
        if not items:
            raise serializers.ValidationError("A delivery must include at least one item.")
        return items


# ---------------------------------------------------------------------------
# Returns
# ---------------------------------------------------------------------------


class SalesReturnItemSerializer(serializers.ModelSerializer):
    item = _ItemEmbedSerializer(read_only=True)
    # Denormalized from sales_item.rate — lets a returns list show an
    # estimated value (qty x rate) without a second round trip per row.
    rate = serializers.DecimalField(source="sales_item.rate", max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = SalesReturnItem
        fields = ["id", "sales_item", "item", "quantity_returned", "condition", "notes", "rate"]
        read_only_fields = ["id"]


class SalesReturnSerializer(serializers.ModelSerializer):
    """Read shape for a return."""

    items = SalesReturnItemSerializer(many=True, read_only=True)
    customer = _CustomerEmbedSerializer(read_only=True)
    created_by = _UserEmbedSerializer(read_only=True)
    approved_by = _UserEmbedSerializer(read_only=True)
    processed_by = _UserEmbedSerializer(read_only=True)
    # Denormalized from sale.sale_number so a top-level "all returns"
    # list (not scoped to one sale) can show a readable reference
    # instead of a bare UUID.
    sale_number = serializers.CharField(source="sale.sale_number", read_only=True)
    refund_amount = serializers.SerializerMethodField()

    class Meta:
        model = SalesReturn
        fields = [
            "id", "return_number", "sale", "sale_number", "customer", "return_date", "reason",
            "condition", "status", "notes", "items",
            "deduction_amount", "deduction_notes", "refund_amount",
            "created_by", "approved_by", "approved_at", "processed_by", "processed_at",
            "cancelled_by", "cancelled_at", "cancel_reason", "created_at",
        ]
        read_only_fields = [
            "id", "return_number", "sale_number", "customer", "status", "refund_amount",
            "deduction_amount", "deduction_notes",
            "created_by", "approved_by", "approved_at", "processed_by", "processed_at",
            "cancelled_by", "cancelled_at", "cancel_reason", "created_at",
        ]

    def get_refund_amount(self, obj):
        total = obj.refund_payments.filter(is_cancelled=False).aggregate(total=Sum("amount"))["total"]
        return total or Decimal("0")


class SalesReturnLineInputSerializer(serializers.Serializer):
    sales_item = serializers.PrimaryKeyRelatedField(queryset=SalesItem.objects.all())
    quantity = serializers.DecimalField(max_digits=14, decimal_places=3, min_value=Decimal("0.001"))
    condition = serializers.ChoiceField(choices=SalesReturn.CONDITION_CHOICES, required=False)
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class SalesReturnRequestSerializer(serializers.Serializer):
    """Write shape for POST-ing a new return request. The actual work
    happens in apps.sales.services.request_return, called by the view."""

    return_date = serializers.DateField(required=False)
    reason = serializers.CharField(required=False, allow_blank=True, default="")
    condition = serializers.ChoiceField(choices=SalesReturn.CONDITION_CHOICES, default=SalesReturn.GOOD)
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    items = SalesReturnLineInputSerializer(many=True)

    def validate_items(self, items):
        if not items:
            raise serializers.ValidationError("A return must include at least one item.")
        return items


class SalesReturnProcessSerializer(serializers.Serializer):
    """
    Write shape for POST-ing the `process` action. `warehouse` is where
    the returned goods are physically going back into. The refund/
    deduction fields are all optional (module spec addendum) — a return
    can be an exchange or store credit with no cash movement at all, and
    even when there is a refund, it may be less than the return's full
    value if compensation (e.g. transport charges) was deducted.
    """

    warehouse = serializers.UUIDField(required=False)
    refund_amount = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0"), required=False)
    refund_method = serializers.ChoiceField(choices=SalesPayment.PAYMENT_METHOD_CHOICES, required=False)
    deduction_amount = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0"), required=False)
    deduction_notes = serializers.CharField(required=False, allow_blank=True, default="")


# ---------------------------------------------------------------------------
# Payments
# ---------------------------------------------------------------------------


class SalesPaymentSerializer(serializers.ModelSerializer):
    recorded_by = _UserEmbedSerializer(read_only=True)
    cancelled_by = _UserEmbedSerializer(read_only=True)

    class Meta:
        model = SalesPayment
        fields = [
            "id", "sale", "amount", "payment_method", "payment_date",
            "reference_number", "notes", "recorded_by",
            "is_refund", "related_return",
            "is_cancelled", "cancelled_by", "cancelled_at", "cancel_reason",
            "created_at",
        ]
        read_only_fields = [
            "id", "recorded_by", "is_refund", "related_return", "is_cancelled", "cancelled_by", "cancelled_at",
            "cancel_reason", "created_at",
        ]


# ---------------------------------------------------------------------------
# Customer-provided documents
# ---------------------------------------------------------------------------


class SalesDocumentSerializer(serializers.ModelSerializer):
    uploaded_by = _UserEmbedSerializer(read_only=True)

    class Meta:
        model = SalesDocument
        fields = ["id", "sale", "sales_return", "document_type", "file", "notes", "uploaded_by", "created_at"]
        read_only_fields = ["id", "uploaded_by", "created_at"]
