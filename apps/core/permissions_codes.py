"""
Permission codes for the entire ERP system.

Using constants instead of magic strings prevents typos and makes refactoring easier.
All permission checks should use these constants, not hardcoded strings.

Usage:
    from apps.core.permissions_codes import CUSTOMER_VIEW
    
    class CustomerViewSet(viewsets.ModelViewSet):
        required_permission_code = CUSTOMER_VIEW
"""

# =============================================================================
# ACCOUNTS & AUTHENTICATION
# =============================================================================
USER_VIEW = "user.view"
USER_CREATE = "user.create"
USER_EDIT = "user.edit"
USER_DELETE = "user.delete"
USER_ACTIVATE = "user.activate"
USER_DEACTIVATE = "user.deactivate"

ROLE_VIEW = "role.view"
ROLE_CREATE = "role.create"
ROLE_EDIT = "role.edit"
ROLE_DELETE = "role.delete"
ROLE_ASSIGN = "role.assign"

PERMISSION_VIEW = "permission.view"
PERMISSION_MANAGE = "permission.manage"

# =============================================================================
# ORGANIZATION & SETTINGS
# =============================================================================
ORGANIZATION_VIEW = "organization.view"
ORGANIZATION_EDIT = "organization.edit"

WAREHOUSE_VIEW = "warehouse.view"
WAREHOUSE_CREATE = "warehouse.create"
WAREHOUSE_EDIT = "warehouse.edit"
WAREHOUSE_DELETE = "warehouse.delete"

SYSTEM_SETTING_VIEW = "system_setting.view"
SYSTEM_SETTING_EDIT = "system_setting.edit"

# =============================================================================
# CUSTOMERS (Phase 2)
# =============================================================================
CUSTOMER_VIEW = "customer.view"
CUSTOMER_CREATE = "customer.create"
CUSTOMER_EDIT = "customer.edit"
CUSTOMER_DELETE = "customer.delete"
CUSTOMER_BLOCK = "customer.block"
CUSTOMER_UNBLOCK = "customer.unblock"
CUSTOMER_EXPORT = "customer.export"

CUSTOMER_DOCUMENT_VIEW = "customer_document.view"
CUSTOMER_DOCUMENT_UPLOAD = "customer_document.upload"
CUSTOMER_DOCUMENT_DELETE = "customer_document.delete"

CUSTOMER_MATERIAL_VIEW = "customer_material.view"
CUSTOMER_MATERIAL_MANAGE = "customer_material.manage"

# =============================================================================
# SUPPLIERS (Phase 3)
# =============================================================================
SUPPLIER_VIEW = "supplier.view"
SUPPLIER_CREATE = "supplier.create"
SUPPLIER_EDIT = "supplier.edit"
SUPPLIER_DELETE = "supplier.delete"
SUPPLIER_BLOCK = "supplier.block"
SUPPLIER_UNBLOCK = "supplier.unblock"
SUPPLIER_EXPORT = "supplier.export"

SUPPLIER_DOCUMENT_VIEW = "supplier_document.view"
SUPPLIER_DOCUMENT_UPLOAD = "supplier_document.upload"
SUPPLIER_DOCUMENT_DELETE = "supplier_document.delete"

SUPPLIER_MATERIAL_VIEW = "supplier_material.view"
SUPPLIER_MATERIAL_MANAGE = "supplier_material.manage"

MATERIAL_CATEGORY_VIEW = "material_category.view"
MATERIAL_CATEGORY_MANAGE = "material_category.manage"

SUPPLIER_CATEGORY_VIEW = "supplier_category.view"
SUPPLIER_CATEGORY_MANAGE = "supplier_category.manage"

# =============================================================================
# INVENTORY (Future Module - Phase 2)
# =============================================================================
INVENTORY_VIEW = "inventory.view"
INVENTORY_ADJUST = "inventory.adjust"
INVENTORY_TRANSFER = "inventory.transfer"

MATERIAL_VIEW = "material.view"
MATERIAL_CREATE = "material.create"
MATERIAL_EDIT = "material.edit"
MATERIAL_DELETE = "material.delete"

STOCK_LEVEL_VIEW = "stock_level.view"
STOCK_MOVEMENT_VIEW = "stock_movement.view"
STOCK_MOVEMENT_CREATE = "stock_movement.create"

# =============================================================================
# PURCHASES (Future Module - Phase 3)
# =============================================================================
PURCHASE_VIEW = "purchase.view"
PURCHASE_CREATE = "purchase.create"
PURCHASE_EDIT = "purchase.edit"
PURCHASE_DELETE = "purchase.delete"
PURCHASE_APPROVE = "purchase.approve"
PURCHASE_CANCEL = "purchase.cancel"

PURCHASE_ORDER_VIEW = "purchase_order.view"
PURCHASE_ORDER_CREATE = "purchase_order.create"
PURCHASE_ORDER_EDIT = "purchase_order.edit"
PURCHASE_ORDER_APPROVE = "purchase_order.approve"

GOODS_RECEIPT_VIEW = "goods_receipt.view"
GOODS_RECEIPT_CREATE = "goods_receipt.create"

SUPPLIER_INVOICE_VIEW = "supplier_invoice.view"
SUPPLIER_INVOICE_CREATE = "supplier_invoice.create"
SUPPLIER_INVOICE_APPROVE = "supplier_invoice.approve"

PURCHASE_RETURN_VIEW = "purchase_return.view"
PURCHASE_RETURN_CREATE = "purchase_return.create"
PURCHASE_RETURN_APPROVE = "purchase_return.approve"

# =============================================================================
# SALES (Future Module - Phase 3)
# =============================================================================
SALES_VIEW = "sales.view"
SALES_CREATE = "sales.create"
SALES_EDIT = "sales.edit"
SALES_DELETE = "sales.delete"
SALES_APPROVE = "sales.approve"
SALES_CANCEL = "sales.cancel"

SALES_ORDER_VIEW = "sales_order.view"
SALES_ORDER_CREATE = "sales_order.create"
SALES_ORDER_EDIT = "sales_order.edit"
SALES_ORDER_APPROVE = "sales_order.approve"

DELIVERY_VIEW = "delivery.view"
DELIVERY_CREATE = "delivery.create"

CUSTOMER_INVOICE_VIEW = "customer_invoice.view"
CUSTOMER_INVOICE_CREATE = "customer_invoice.create"
CUSTOMER_INVOICE_APPROVE = "customer_invoice.approve"

SALES_RETURN_VIEW = "sales_return.view"
SALES_RETURN_CREATE = "sales_return.create"
SALES_RETURN_APPROVE = "sales_return.approve"

# =============================================================================
# KHATA / LEDGER (Future Module - Phase 4)
# =============================================================================
KHATA_VIEW = "khata.view"
KHATA_MANAGE = "khata.manage"

CHART_OF_ACCOUNTS_VIEW = "chart_of_accounts.view"
CHART_OF_ACCOUNTS_MANAGE = "chart_of_accounts.manage"

JOURNAL_ENTRY_VIEW = "journal_entry.view"
JOURNAL_ENTRY_CREATE = "journal_entry.create"
JOURNAL_ENTRY_EDIT = "journal_entry.edit"
JOURNAL_ENTRY_DELETE = "journal_entry.delete"
JOURNAL_ENTRY_POST = "journal_entry.post"

LEDGER_VIEW = "ledger.view"
LEDGER_EXPORT = "ledger.export"

PAYMENT_VIEW = "payment.view"
PAYMENT_CREATE = "payment.create"
PAYMENT_EDIT = "payment.edit"
PAYMENT_DELETE = "payment.delete"
PAYMENT_APPROVE = "payment.approve"

RECEIPT_VIEW = "receipt.view"
RECEIPT_CREATE = "receipt.create"
RECEIPT_EDIT = "receipt.edit"
RECEIPT_DELETE = "receipt.delete"
RECEIPT_APPROVE = "receipt.approve"

BANK_RECONCILIATION_VIEW = "bank_reconciliation.view"
BANK_RECONCILIATION_MANAGE = "bank_reconciliation.manage"

TRIAL_BALANCE_VIEW = "trial_balance.view"
TRIAL_BALANCE_EXPORT = "trial_balance.export"

# =============================================================================
# REPORTS (Future Module - Phase 4)
# =============================================================================
REPORT_VIEW = "report.view"
REPORT_EXPORT = "report.export"
REPORT_MANAGE = "report.manage"

BALANCE_SHEET_VIEW = "balance_sheet.view"
BALANCE_SHEET_EXPORT = "balance_sheet.export"

PROFIT_LOSS_VIEW = "profit_loss.view"
PROFIT_LOSS_EXPORT = "profit_loss.export"

AGING_REPORT_VIEW = "aging_report.view"
AGING_REPORT_EXPORT = "aging_report.export"

# =============================================================================
# AUDIT & COMPLIANCE
# =============================================================================
AUDIT_LOG_VIEW = "audit_log.view"
AUDIT_LOG_EXPORT = "audit_log.export"

LOGIN_HISTORY_VIEW = "login_history.view"
LOGIN_HISTORY_EXPORT = "login_history.export"

SESSION_MANAGE = "session.manage"
SESSION_TERMINATE = "session.terminate"

# =============================================================================
# NOTIFICATIONS (Future Module)
# =============================================================================
NOTIFICATION_VIEW = "notification.view"
NOTIFICATION_DISMISS = "notification.dismiss"
NOTIFICATION_MANAGE = "notification.manage"

# =============================================================================
# EMPLOYEES (Future Module)
# =============================================================================
EMPLOYEE_VIEW = "employee.view"
EMPLOYEE_CREATE = "employee.create"
EMPLOYEE_EDIT = "employee.edit"
EMPLOYEE_DELETE = "employee.delete"

PAYROLL_VIEW = "payroll.view"
PAYROLL_MANAGE = "payroll.manage"
PAYROLL_PROCESS = "payroll.process"

# =============================================================================
# CASHBOOK (Future Module)
# =============================================================================
CASHBOOK_VIEW = "cashbook.view"
CASHBOOK_ENTRY_CREATE = "cashbook_entry.create"
CASHBOOK_ENTRY_EDIT = "cashbook_entry.edit"
CASHBOOK_ENTRY_DELETE = "cashbook_entry.delete"
CASHBOOK_ENTRY_APPROVE = "cashbook_entry.approve"
