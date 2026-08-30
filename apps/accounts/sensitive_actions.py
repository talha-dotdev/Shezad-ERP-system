"""
Phase 9 — Owner-Verified Sensitive Actions.

Central registry of every action that requires a verification code emailed
to the organization's Owner (never to the person performing the action)
before it may be carried out. Each entry maps an `action_code` — what an
OwnerActionOTP is bound to, and what the frontend passes to
POST /v1/auth/owner-otp/request/ and /verify/ — to:

  - `permission_code`: the ordinary Role/Permission code
    (apps.accounts.permissions.HasPermissionCode-style) the requesting
    user must already hold. This is checked BEFORE any OTP is ever
    issued (see OwnerActionRequestView) — Owner-OTP is an extra layer on
    top of the normal permission system, never a substitute for it.
  - `label`: human-readable description used in the email sent to the
    Owner and in OwnerVerificationLog.

Only the User Management actions below are wired up to an actual view so
far (see UserViewSet/UserRoleViewSet in views.py) — those are the
concrete "Delete user / Disable user / Change high-level role / Promote
to Owner" cases from the security spec, and they live in this same app.

Extending this to another app's sensitive endpoints (a Khata/Sales/
Purchases delete, a major inventory adjustment, etc.) requires no schema
change: register a new action_code here, then guard that view with
apps.accounts.permissions.require_owner_verification(request,
action_code, target_id) — or RequiresOwnerVerification with
`owner_action_code` set, for a plain single-object destroy — exactly the
way UserViewSet.perform_destroy does below.
"""

DELETE_USER = "user.delete"
DISABLE_USER = "user.disable"
CHANGE_USER_ROLE = "user.change_role"
PROMOTE_TO_OWNER = "user.promote_owner"

# Inventory (Inventory Security update) — see apps/inventory/views.py,
# StockViewSet.add_opening_stock. Bound not to an object id but to a
# canonical string encoding item+warehouse+quantity+unit_cost (see
# apps.inventory.views._opening_stock_target_id), so changing ANY of
# those four fields after requesting a code invalidates it —
# require_owner_verification's plain string-equality check already
# gives this "for free" without any change to the Owner-OTP machinery
# itself.
ADD_OPENING_STOCK = "inventory.add_opening_stock"

# Existing-stock movements (per user request — same protection as
# ADD_OPENING_STOCK, since these three change real quantity/valuation
# just as directly). See apps/inventory/views.py, StockViewSet.receive/
# issue/adjust.
RECEIVE_STOCK = "inventory.receive_stock"
ISSUE_STOCK = "inventory.issue_stock"
ADJUST_STOCK = "inventory.adjust_stock"

# Sales (pre-handover fix) — see apps/sales/views.py,
# SalesOrderViewSet.confirm. Bound to a canonical string encoding the
# sale id plus every below-cost line's (item, rate, quantity) — see
# apps.sales.views._below_cost_sale_target_id — so editing any flagged
# item's price/quantity after requesting a code invalidates it, exactly
# like ADD_OPENING_STOCK above.
BELOW_COST_SALE = "sale.confirm_below_cost"

# Editing an already-locked (non-Draft) Sale/Purchase — per user request:
# a still-Draft record can be freely edited (nothing has happened yet),
# but once it's Confirmed/Ordered/Delivered/Received etc. — i.e. it's
# had real business consequences — correcting a mistake in it now
# requires the Owner's sign-off. See apps/sales/views.py
# SalesOrderViewSet.update and apps/purchases/views.py
# PurchaseOrderViewSet.perform_update.
EDIT_LOCKED_SALE = "sale.edit_locked"
EDIT_LOCKED_PURCHASE = "purchase.edit_locked"

# Backup & Recovery -- Restore (see apps/core/backup_views.py
# RestoreRunView). Bound to the id of the BackupRecord being restored
# FROM (target_id) -- so picking a different backup after requesting a
# code invalidates it, exactly like ADD_OPENING_STOCK/BELOW_COST_SALE
# above. Uses the same "security.owner_settings" permission code as the
# rest of Settings -> Backup & Recovery, not a new one.
RESTORE_DATABASE = "backup.restore_database"

SENSITIVE_ACTIONS = {
    DELETE_USER: {
        "permission_code": "user.manage",
        "label": "Delete a user account",
    },
    DISABLE_USER: {
        "permission_code": "user.manage",
        "label": "Disable a user account",
    },
    CHANGE_USER_ROLE: {
        "permission_code": "role.manage",
        "label": "Remove a user's Owner role assignment",
    },
    PROMOTE_TO_OWNER: {
        "permission_code": "role.manage",
        "label": "Grant the Owner role to a user",
    },
    ADD_OPENING_STOCK: {
        "permission_code": "inventory.adjust",
        "label": "Add opening stock to inventory",
    },
    RECEIVE_STOCK: {
        "permission_code": "inventory.adjust",
        "label": "Receive stock into inventory",
    },
    ISSUE_STOCK: {
        "permission_code": "inventory.adjust",
        "label": "Issue stock out of inventory",
    },
    ADJUST_STOCK: {
        "permission_code": "inventory.adjust",
        "label": "Adjust an inventory stock count",
    },
    BELOW_COST_SALE: {
        "permission_code": "sale.confirm",
        "label": "Confirm a sale below inventory average cost",
    },
    EDIT_LOCKED_SALE: {
        "permission_code": "sale.update",
        "label": "Edit a sale that's no longer a draft",
    },
    EDIT_LOCKED_PURCHASE: {
        "permission_code": "purchase.update",
        "label": "Edit a purchase that's no longer a draft",
    },
    RESTORE_DATABASE: {
        "permission_code": "security.owner_settings",
        "label": "Restore the database from a backup",
    },
}


def get_sensitive_action(action_code):
    return SENSITIVE_ACTIONS.get(action_code)
