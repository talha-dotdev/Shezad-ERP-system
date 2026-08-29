from django.contrib import admin

from apps.sales.models import (
    SalesDelivery,
    SalesDeliveryItem,
    SalesDocument,
    SalesItem,
    SalesOrder,
    SalesPayment,
    SalesReturn,
    SalesReturnItem,
)


class SalesItemInline(admin.TabularInline):
    model = SalesItem
    extra = 0
    fields = ["item", "unit", "quantity_ordered", "rate", "discount", "tax", "line_total", "delivered_quantity", "returned_quantity"]
    readonly_fields = ["line_total", "delivered_quantity", "returned_quantity"]
    raw_id_fields = ["item"]


@admin.register(SalesOrder)
class SalesOrderAdmin(admin.ModelAdmin):
    list_display = [
        "sale_number", "customer_display_name", "sale_date", "warehouse",
        "status", "payment_status", "grand_total", "amount_paid", "amount_due",
        "organization",
    ]
    list_filter = ["status", "payment_status", "warehouse", "organization"]
    search_fields = [
        "sale_number", "customer__name", "customer__phone",
        "walk_in_customer_name", "walk_in_customer_phone",
    ]
    readonly_fields = [
        "sale_number", "subtotal", "grand_total", "amount_paid", "amount_due",
        "created_by", "confirmed_by", "confirmed_at", "cancelled_by", "cancelled_at",
        "created_at", "updated_at",
    ]
    raw_id_fields = ["organization", "customer", "warehouse", "created_by", "confirmed_by", "cancelled_by"]
    date_hierarchy = "sale_date"
    ordering = ["-sale_date", "-created_at"]
    inlines = [SalesItemInline]

    def customer_display_name(self, obj):
        return obj.customer_display_name

    customer_display_name.short_description = "Customer"

    def has_delete_permission(self, request, obj=None):
        # Matches the API's own rule (SalesOrderViewSet.perform_destroy)
        # — a sale is Cancelled, never deleted, so history stays intact.
        return False


@admin.register(SalesItem)
class SalesItemAdmin(admin.ModelAdmin):
    list_display = ["sale", "item", "unit", "quantity_ordered", "rate", "delivered_quantity", "returned_quantity", "organization"]
    list_filter = ["unit", "organization"]
    search_fields = ["sale__sale_number", "item__name", "item__item_code"]
    raw_id_fields = ["organization", "sale", "item"]


class SalesDeliveryItemInline(admin.TabularInline):
    model = SalesDeliveryItem
    extra = 0
    raw_id_fields = ["sales_item"]


@admin.register(SalesDelivery)
class SalesDeliveryAdmin(admin.ModelAdmin):
    list_display = ["delivery_number", "sale", "warehouse", "delivery_date", "delivered_by", "organization"]
    list_filter = ["warehouse", "organization"]
    search_fields = ["delivery_number", "sale__sale_number"]
    readonly_fields = ["delivery_number", "created_at", "updated_at"]
    raw_id_fields = ["organization", "sale", "warehouse", "delivered_by"]
    date_hierarchy = "delivery_date"
    ordering = ["-delivery_date", "-created_at"]
    inlines = [SalesDeliveryItemInline]

    def has_delete_permission(self, request, obj=None):
        # A delivery already moved stock (via apps.inventory.services);
        # deleting the record here would leave that StockMovement
        # orphaned from its cause. Reverse the effect with a return
        # instead, same as everywhere else in this module.
        return False


class SalesReturnItemInline(admin.TabularInline):
    model = SalesReturnItem
    extra = 0
    raw_id_fields = ["sales_item", "item"]


@admin.register(SalesReturn)
class SalesReturnAdmin(admin.ModelAdmin):
    list_display = ["return_number", "sale", "customer", "return_date", "condition", "status", "deduction_amount", "organization"]
    list_filter = ["status", "condition", "organization"]
    search_fields = ["return_number", "sale__sale_number", "customer__name"]
    readonly_fields = [
        "return_number", "created_by", "approved_by", "approved_at",
        "processed_by", "processed_at", "cancelled_by", "cancelled_at", "created_at", "updated_at",
    ]
    raw_id_fields = ["organization", "sale", "customer", "created_by", "approved_by", "processed_by", "cancelled_by"]
    date_hierarchy = "return_date"
    ordering = ["-return_date", "-created_at"]
    inlines = [SalesReturnItemInline]

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(SalesPayment)
class SalesPaymentAdmin(admin.ModelAdmin):
    list_display = ["sale", "amount", "is_refund", "payment_method", "payment_date", "is_cancelled", "recorded_by", "organization"]
    list_filter = ["payment_method", "is_refund", "is_cancelled", "organization"]
    search_fields = ["sale__sale_number", "reference_number"]
    readonly_fields = ["is_refund", "related_return", "recorded_by", "cancelled_by", "cancelled_at", "created_at", "updated_at"]
    raw_id_fields = ["organization", "sale", "related_return", "recorded_by", "cancelled_by"]
    date_hierarchy = "payment_date"
    ordering = ["-payment_date", "-created_at"]

    def has_delete_permission(self, request, obj=None):
        # A payment is reversed by cancelling it (is_cancelled flag),
        # never deleted — see apps.sales.services.cancel_payment.
        return False


@admin.register(SalesDocument)
class SalesDocumentAdmin(admin.ModelAdmin):
    list_display = ["sale", "sales_return", "document_type", "file", "uploaded_by", "created_at", "organization"]
    list_filter = ["document_type", "organization"]
    search_fields = ["sale__sale_number", "notes"]
    readonly_fields = ["uploaded_by", "created_at", "updated_at"]
    raw_id_fields = ["organization", "sale", "sales_return", "uploaded_by"]
    ordering = ["-created_at"]
