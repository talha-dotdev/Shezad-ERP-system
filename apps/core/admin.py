from django.contrib import admin

from .models import AuditLog, Organization, SystemSetting, Warehouse


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "business_type", "default_currency", "is_active", "created_at")
    search_fields = ("name",)
    list_filter = ("is_active",)
    fields = ("name", "business_type", "default_currency", "timezone", "is_active", "address", "phone", "email")


@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ("name", "organization", "is_main", "is_active", "created_at")
    search_fields = ("name", "organization__name")
    list_filter = ("is_active", "is_main")


@admin.register(SystemSetting)
class SystemSettingAdmin(admin.ModelAdmin):
    list_display = ("key", "organization", "updated_at")
    search_fields = ("key", "organization__name")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("entity_table", "entity_id", "action_type", "actor", "organization", "created_at")
    search_fields = ("entity_table", "entity_id")
    list_filter = ("action_type", "entity_table")
    ordering = ("-created_at",)

    # Audit logs are immutable and must never be editable/deletable from the
    # admin, including by superusers (Database Architecture, Section 3.5).
    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
