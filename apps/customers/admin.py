from django.contrib import admin

from .models import Customer


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "organization",
        "customer_type",
        "phone",
        "city",
        "is_active",
        "is_deleted",
        "created_at",
    )
    search_fields = ("name", "phone", "email", "city")
    list_filter = ("customer_type", "is_active", "is_deleted", "organization")
    ordering = ("name",)

    # Archiving/restoring should go through the API (which writes an
    # AuditLog entry and enforces permission codes) rather than the admin
    # hard-deleting a row — keep the admin's own delete action disabled.
    def has_delete_permission(self, request, obj=None):
        return False
