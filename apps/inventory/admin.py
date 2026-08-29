from django.contrib import admin

from apps.inventory.models import Item, Stock, StockMovement, StockTransfer


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = [
        "item_code", "name", "category", "unit", "purchase_price",
        "selling_price", "reorder_level", "is_active", "is_deleted", "organization",
    ]
    list_filter = ["is_active", "is_deleted", "category", "unit", "organization"]
    search_fields = ["item_code", "name", "barcode", "description"]
    ordering = ["-created_at"]
    raw_id_fields = ["category", "created_by", "organization", "deleted_by"]


@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = [
        "item", "warehouse", "quantity", "reserved_quantity",
        "average_cost", "organization",
    ]
    list_filter = ["warehouse", "organization"]
    search_fields = ["item__name", "item__item_code"]
    raw_id_fields = ["item", "warehouse", "organization"]


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = [
        "created_at", "movement_type", "item", "warehouse", "quantity",
        "before_quantity", "after_quantity", "created_by", "organization",
    ]
    list_filter = ["movement_type", "warehouse", "organization"]
    search_fields = ["item__name", "item__item_code", "reference", "reason"]
    raw_id_fields = ["item", "warehouse", "created_by", "organization", "related_movement"]
    ordering = ["-created_at"]

    def has_change_permission(self, request, obj=None):
        # Movements are an immutable ledger — even superusers shouldn't
        # edit history from the admin. Viewing is still allowed.
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(StockTransfer)
class StockTransferAdmin(admin.ModelAdmin):
    list_display = [
        "created_at", "item", "source_warehouse", "destination_warehouse",
        "quantity", "status", "created_by", "organization",
    ]
    list_filter = ["status", "source_warehouse", "destination_warehouse", "organization"]
    search_fields = ["item__name", "item__item_code", "reference", "reason"]
    raw_id_fields = [
        "item", "source_warehouse", "destination_warehouse", "out_movement", "in_movement",
        "created_by", "completed_by", "cancelled_by", "organization",
    ]
    ordering = ["-created_at"]
