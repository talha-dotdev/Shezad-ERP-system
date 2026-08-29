from django.contrib import admin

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


class PurchaseItemInline(admin.TabularInline):
    model = PurchaseItem
    extra = 0
    fields = ["item", "quantity", "unit", "rate", "discount_amount", "tax_amount", "line_total", "received_quantity", "returned_quantity"]
    readonly_fields = ["received_quantity", "returned_quantity"]


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = [
        "purchase_number", "supplier", "warehouse", "order_date", "status",
        "payment_status", "grand_total", "amount_paid", "organization",
    ]
    list_filter = ["status", "payment_status", "warehouse", "organization"]
    search_fields = ["purchase_number", "supplier__company_name", "notes"]
    ordering = ["-created_at"]
    raw_id_fields = ["supplier", "warehouse", "created_by", "cancelled_by", "organization"]
    readonly_fields = ["purchase_number"]
    inlines = [PurchaseItemInline]


class GoodsReceiptItemInline(admin.TabularInline):
    model = GoodsReceiptItem
    extra = 0
    fields = ["purchase_item", "received_quantity", "stock_movement", "notes"]
    readonly_fields = ["stock_movement"]


@admin.register(GoodsReceipt)
class GoodsReceiptAdmin(admin.ModelAdmin):
    list_display = ["receipt_number", "purchase", "supplier", "receipt_date", "status", "received_by", "organization"]
    list_filter = ["status", "organization"]
    search_fields = ["receipt_number", "purchase__purchase_number", "supplier__company_name"]
    ordering = ["-created_at"]
    raw_id_fields = ["purchase", "supplier", "received_by", "organization"]
    readonly_fields = ["receipt_number"]
    inlines = [GoodsReceiptItemInline]


class PurchaseReturnItemInline(admin.TabularInline):
    model = PurchaseReturnItem
    extra = 0
    fields = ["purchase_item", "returned_quantity", "rate", "return_amount", "condition", "stock_movement"]
    readonly_fields = ["stock_movement"]


@admin.register(PurchaseReturn)
class PurchaseReturnAdmin(admin.ModelAdmin):
    list_display = ["return_number", "purchase", "supplier", "return_date", "status", "deduction_amount", "transport_charges", "total_return_amount", "organization"]
    list_filter = ["status", "organization"]
    search_fields = ["return_number", "purchase__purchase_number", "supplier__company_name"]
    ordering = ["-created_at"]
    raw_id_fields = ["purchase", "supplier", "created_by", "approved_by", "processed_by", "cancelled_by", "organization"]
    readonly_fields = ["return_number"]
    inlines = [PurchaseReturnItemInline]


@admin.register(PurchasePayment)
class PurchasePaymentAdmin(admin.ModelAdmin):
    list_display = ["purchase", "amount", "method", "payment_date", "recorded_by", "organization"]
    list_filter = ["method", "organization"]
    search_fields = ["purchase__purchase_number", "reference"]
    ordering = ["-payment_date"]
    raw_id_fields = ["purchase", "recorded_by", "organization"]


@admin.register(SupplierBill)
class SupplierBillAdmin(admin.ModelAdmin):
    list_display = ["purchase", "original_filename", "is_active", "uploaded_by", "created_at", "organization"]
    list_filter = ["is_active", "organization"]
    search_fields = ["purchase__purchase_number", "original_filename"]
    ordering = ["-created_at"]
    raw_id_fields = ["purchase", "uploaded_by", "deleted_by", "replaced_by", "organization"]
