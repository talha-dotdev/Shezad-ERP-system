from django.contrib import admin

from .models import (
    Attendance,
    Department,
    Designation,
    Employee,
    EmployeeAdvance,
    EmployeeDocument,
    EmployeeLedgerEntry,
)


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "organization", "is_active", "created_at")
    list_filter = ("is_active", "organization")
    search_fields = ("name", "description")
    ordering = ("name",)


@admin.register(Designation)
class DesignationAdmin(admin.ModelAdmin):
    list_display = ("name", "organization", "is_active", "created_at")
    list_filter = ("is_active", "organization")
    search_fields = ("name", "description")
    ordering = ("name",)


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = (
        "employee_code",
        "full_name",
        "organization",
        "department",
        "designation",
        "employment_type",
        "status",
        "is_deleted",
        "created_at",
    )
    list_filter = ("status", "employment_type", "is_deleted", "organization", "department")
    search_fields = ("employee_code", "full_name", "mobile", "cnic", "city")
    ordering = ("full_name",)
    raw_id_fields = ("organization", "department", "designation", "supervisor", "created_by")

    # Archiving/restoring should go through the API (writes an AuditLog
    # entry and enforces permission codes) — same rationale as
    # apps.customers.admin.CustomerAdmin.
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(EmployeeDocument)
class EmployeeDocumentAdmin(admin.ModelAdmin):
    list_display = ("employee", "document_type", "organization", "created_at")
    list_filter = ("document_type", "organization")
    search_fields = ("employee__full_name", "employee__employee_code")
    raw_id_fields = ("employee", "organization", "uploaded_by")


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ("employee", "date", "status", "check_in", "check_out", "organization")
    list_filter = ("status", "organization")
    search_fields = ("employee__full_name", "employee__employee_code")
    ordering = ("-date",)
    raw_id_fields = ("employee", "organization", "created_by")


@admin.register(EmployeeAdvance)
class EmployeeAdvanceAdmin(admin.ModelAdmin):
    list_display = ("employee", "amount", "remaining_amount", "status", "advance_date", "organization")
    list_filter = ("status", "organization")
    search_fields = ("employee__full_name", "employee__employee_code", "reference")
    ordering = ("-advance_date",)
    raw_id_fields = ("employee", "organization", "recorded_by", "cancelled_by")

    # Cancellation must go through apps.employees.services.cancel_ledger_entry
    # (keeps Employee.outstanding_advance_total in sync) — same rationale
    # as apps.customers.admin.CustomerAdmin blocking delete.
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(EmployeeLedgerEntry)
class EmployeeLedgerEntryAdmin(admin.ModelAdmin):
    list_display = (
        "employee",
        "entry_type",
        "direction",
        "amount",
        "balance_after",
        "transaction_date",
        "is_cancelled",
        "organization",
    )
    list_filter = ("entry_type", "direction", "is_cancelled", "organization")
    search_fields = ("employee__full_name", "employee__employee_code", "reference")
    ordering = ("-transaction_date",)
    raw_id_fields = ("employee", "organization", "advance", "recorded_by", "cancelled_by")

    # Posted rows are never deleted or edited (module brief Sections
    # 16/18) — correct them via cancel_ledger_entry instead, same
    # rationale as AuditLog blocking delete at the model layer.
    def has_delete_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False
