from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from apps.core.models import Warehouse
from apps.purchases import services
from apps.purchases.models import (
    GoodsReceipt,
    GoodsReceiptItem,
    PurchaseItem,
    PurchaseOrder,
    PurchasePayment,
    PurchaseReturn,
    PurchaseReturnItem,
    SupplierBill,
)
from apps.suppliers.models import Supplier


def _org_queryset(model, request):
    org = getattr(request.user, "organization", None)
    if org is None:
        return model.objects.none()
    return model.objects.filter(organization=org)


# ---------------------------------------------------------------------------
# Purchase Order + Items
# ---------------------------------------------------------------------------

class PurchaseItemSerializer(serializers.ModelSerializer):
    item_name = serializers.CharField(source="item.name", read_only=True)
    item_code = serializers.CharField(source="item.item_code", read_only=True)
    pending_quantity = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)
    returnable_quantity = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = PurchaseItem
        fields = [
            "id", "item", "item_name", "item_code", "quantity", "unit", "rate",
            "discount_amount", "tax_amount", "line_total", "allocated_charges",
            "landed_unit_cost", "received_quantity", "returned_quantity",
            "pending_quantity", "returnable_quantity", "notes",
        ]
        read_only_fields = [
            "id", "line_total", "allocated_charges", "landed_unit_cost",
            "received_quantity", "returned_quantity",
        ]

    def validate_item(self, item):
        request = self.context.get("request")
        org = getattr(request.user, "organization", None) if request else None
        if org is not None and item.organization_id != org.id:
            raise serializers.ValidationError(_("This item does not belong to your organization."))
        return item

    def validate_quantity(self, value):
        if value <= 0:
            raise serializers.ValidationError(_("Quantity must be greater than zero."))
        return value

    def validate(self, attrs):
        for field in ("rate", "discount_amount", "tax_amount"):
            value = attrs.get(field)
            if value is not None and value < 0:
                raise serializers.ValidationError({field: _("Cannot be negative.")})
        # Pre-handover fix — Unit-of-Measurement families. Only relevant
        # when the client actually sent a `unit` (if omitted, the parent
        # PurchaseOrderDetailSerializer defaults it to item.unit itself,
        # which is trivially always compatible). Rejects the line right
        # here, at creation/edit time — not only once someone later
        # tries to receive/return it — matching the module brief's
        # "TEST 7 — INVALID API REQUEST" expectation.
        unit = attrs.get("unit")
        item = attrs.get("item")
        if unit and item is not None:
            from apps.inventory import services as inventory_services

            try:
                inventory_services.validate_unit_for_item(item, unit)
            except DjangoValidationError as exc:
                raise serializers.ValidationError(exc.message_dict if hasattr(exc, "message_dict") else {"unit": exc.messages})
        return attrs


class PurchaseOrderListSerializer(serializers.ModelSerializer):
    """Lightweight — Purchase list page. No nested items (avoids N+1;
    the list view doesn't need line-level detail)."""

    supplier_name = serializers.CharField(source="supplier.company_name", read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    balance_amount = serializers.DecimalField(max_digits=15, decimal_places=2, read_only=True)

    class Meta:
        model = PurchaseOrder
        fields = [
            "id", "purchase_number", "supplier", "supplier_name", "warehouse", "warehouse_name",
            "order_date", "expected_delivery_date", "status", "payment_status", "payment_method",
            "due_date", "grand_total", "amount_paid", "balance_amount", "created_at",
        ]
        read_only_fields = fields


class PurchaseOrderDetailSerializer(serializers.ModelSerializer):
    """
    Full read/write serializer — Purchase create/edit/detail pages.

    Items are nested and writable, but only while the purchase is still
    DRAFT (see .update()) — once anything has been ordered/received,
    changing line items would silently invalidate receipts already
    recorded against them, so item edits after DRAFT go through
    GoodsReceipt/PurchaseReturn instead, never a plain PATCH here.
    """

    items = PurchaseItemSerializer(many=True)
    supplier_name = serializers.CharField(source="supplier.company_name", read_only=True)
    warehouse_name = serializers.CharField(source="warehouse.name", read_only=True)
    balance_amount = serializers.DecimalField(max_digits=15, decimal_places=2, read_only=True)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True)

    class Meta:
        model = PurchaseOrder
        fields = [
            "id", "purchase_number", "supplier", "supplier_name", "warehouse", "warehouse_name",
            "order_date", "expected_delivery_date", "status", "payment_status", "payment_method",
            "payment_terms_days", "due_date", "subtotal", "discount_amount", "tax_amount",
            "transport_charges", "other_charges", "grand_total", "amount_paid", "balance_amount",
            "notes", "internal_remarks", "items", "created_by", "created_by_name",
            "cancelled_by", "cancelled_at", "cancel_reason", "created_at", "updated_at",
        ]
        read_only_fields = [
            "id", "purchase_number", "status", "payment_status", "subtotal", "discount_amount",
            "tax_amount", "grand_total", "amount_paid", "created_by", "cancelled_by",
            "cancelled_at", "cancel_reason", "created_at", "updated_at",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request is not None:
            self.fields["supplier"].queryset = _org_queryset(Supplier, request).filter(is_deleted=False)
            self.fields["warehouse"].queryset = _org_queryset(Warehouse, request)

    def validate_supplier(self, supplier):
        if supplier.status == "blocked":
            raise serializers.ValidationError(
                _("This supplier is blocked and cannot be used on a new purchase order.")
            )
        return supplier

    def validate_items(self, items):
        if not items:
            raise serializers.ValidationError(_("At least one purchase item is required."))
        return items

    def create(self, validated_data):
        items_data = validated_data.pop("items")
        request = self.context["request"]
        payment_terms_days = validated_data.pop("payment_terms_days", None) or validated_data["supplier"].payment_terms_days
        purchase = PurchaseOrder.objects.create(
            organization=request.user.organization,
            created_by=request.user,
            payment_terms_days=payment_terms_days,
            **validated_data,
        )
        for item_data in items_data:
            item_data.setdefault("unit", item_data["item"].unit)
            PurchaseItem.objects.create(
                organization=purchase.organization, purchase=purchase, **item_data
            )
        services.recalculate_purchase_totals(purchase)
        purchase.refresh_from_db()
        return purchase

    def update(self, instance, validated_data):
        items_data = validated_data.pop("items", None)
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()

        if items_data is not None:
            # Per user request — editing items on an already-Ordered/
            # Received purchase is now allowed (previously hard-blocked
            # here entirely); apps.purchases.views.PurchaseOrderViewSet.
            # perform_update is what actually gates this with Owner-OTP
            # verification when instance.status != DRAFT, before this
            # serializer method is ever reached — so by the time
            # execution gets here, that check has already passed (or
            # wasn't needed because the purchase is still a Draft).
            instance.items.all().delete()
            for item_data in items_data:
                item_data.setdefault("unit", item_data["item"].unit)
                PurchaseItem.objects.create(
                    organization=instance.organization, purchase=instance, **item_data
                )

        services.recalculate_purchase_totals(instance)
        instance.refresh_from_db()
        return instance


# ---------------------------------------------------------------------------
# Goods Receipt
# ---------------------------------------------------------------------------

class GoodsReceiptLineInputSerializer(serializers.Serializer):
    purchase_item = serializers.PrimaryKeyRelatedField(queryset=PurchaseItem.objects.all())
    received_quantity = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0.01"))
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class GoodsReceiptCreateSerializer(serializers.Serializer):
    """Input for creating a receipt — see services.create_goods_receipt."""

    receipt_date = serializers.DateField(required=False)
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    lines = GoodsReceiptLineInputSerializer(many=True)

    def validate_lines(self, lines):
        if not lines:
            raise serializers.ValidationError(_("At least one line is required."))
        return lines


class GoodsReceiptItemSerializer(serializers.ModelSerializer):
    item_name = serializers.CharField(source="purchase_item.item.name", read_only=True)

    class Meta:
        model = GoodsReceiptItem
        fields = ["id", "purchase_item", "item_name", "received_quantity", "stock_movement", "notes"]
        read_only_fields = fields


class GoodsReceiptSerializer(serializers.ModelSerializer):
    items = GoodsReceiptItemSerializer(many=True, read_only=True)
    received_by_name = serializers.CharField(source="received_by.full_name", read_only=True)
    purchase_number = serializers.CharField(source="purchase.purchase_number", read_only=True)
    supplier_name = serializers.CharField(source="supplier.company_name", read_only=True)

    class Meta:
        model = GoodsReceipt
        fields = [
            "id", "receipt_number", "purchase", "purchase_number", "supplier", "supplier_name",
            "receipt_date", "received_by", "received_by_name", "status", "notes", "items", "created_at",
        ]
        read_only_fields = fields


# ---------------------------------------------------------------------------
# Purchase Returns
# ---------------------------------------------------------------------------

class PurchaseReturnLineInputSerializer(serializers.Serializer):
    purchase_item = serializers.PrimaryKeyRelatedField(queryset=PurchaseItem.objects.all())
    returned_quantity = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal("0.01"))
    condition = serializers.ChoiceField(choices=PurchaseReturnItem.CONDITION_CHOICES, default=PurchaseReturnItem.GOOD)
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class PurchaseReturnCreateSerializer(serializers.Serializer):
    """Input for creating a return — see services.create_purchase_return."""

    reason = serializers.CharField()
    return_date = serializers.DateField(required=False)
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    deduction_amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=Decimal("0"), required=False, default=Decimal("0.00"))
    transport_charges = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=Decimal("0"), required=False, default=Decimal("0.00"))
    lines = PurchaseReturnLineInputSerializer(many=True)

    def validate_lines(self, lines):
        if not lines:
            raise serializers.ValidationError(_("At least one line is required."))
        return lines


class PurchaseReturnItemSerializer(serializers.ModelSerializer):
    item_name = serializers.CharField(source="purchase_item.item.name", read_only=True)

    class Meta:
        model = PurchaseReturnItem
        fields = [
            "id", "purchase_item", "item_name", "returned_quantity", "rate",
            "return_amount", "condition", "stock_movement", "notes",
        ]
        read_only_fields = fields


class PurchaseReturnSerializer(serializers.ModelSerializer):
    items = PurchaseReturnItemSerializer(many=True, read_only=True)
    purchase_number = serializers.CharField(source="purchase.purchase_number", read_only=True)
    supplier_name = serializers.CharField(source="supplier.company_name", read_only=True)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True)
    gross_return_value = serializers.DecimalField(max_digits=15, decimal_places=2, read_only=True)

    class Meta:
        model = PurchaseReturn
        fields = [
            "id", "return_number", "purchase", "purchase_number", "supplier", "supplier_name",
            "return_date", "reason", "status", "gross_return_value", "deduction_amount",
            "transport_charges", "total_return_amount", "notes", "items",
            "created_by", "created_by_name", "approved_by", "approved_at",
            "processed_by", "processed_at", "cancelled_by", "cancelled_at", "created_at",
        ]
        read_only_fields = fields


# ---------------------------------------------------------------------------
# Payments
# ---------------------------------------------------------------------------

class PurchasePaymentInputSerializer(serializers.Serializer):
    """Input for recording a payment — see services.record_purchase_payment."""

    amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=Decimal("0.01"))
    method = serializers.ChoiceField(choices=PurchasePayment._meta.get_field("method").choices)
    payment_date = serializers.DateField(required=False)
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class PurchasePaymentSerializer(serializers.ModelSerializer):
    recorded_by_name = serializers.CharField(source="recorded_by.full_name", read_only=True)

    class Meta:
        model = PurchasePayment
        fields = [
            "id", "purchase", "amount", "method", "payment_date", "reference",
            "notes", "recorded_by", "recorded_by_name", "created_at",
        ]
        read_only_fields = fields


# ---------------------------------------------------------------------------
# Supplier Bill (original uploaded document)
# ---------------------------------------------------------------------------

class SupplierBillSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source="uploaded_by.full_name", read_only=True)

    class Meta:
        model = SupplierBill
        fields = [
            "id", "purchase", "file", "original_filename", "is_active",
            "uploaded_by", "uploaded_by_name", "replaced_by", "created_at",
        ]
        read_only_fields = ["id", "is_active", "uploaded_by", "replaced_by", "created_at"]

    def validate_purchase(self, purchase):
        request = self.context.get("request")
        org = getattr(request.user, "organization", None) if request else None
        if org is not None and purchase.organization_id != org.id:
            raise serializers.ValidationError(_("This purchase does not belong to your organization."))
        return purchase
