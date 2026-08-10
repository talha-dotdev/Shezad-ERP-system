from rest_framework import permissions

# NOTE: None of the classes below are currently wired into
# apps/suppliers/views.py — SupplierViewSet etc. use the shared
# HasPermissionCode class (apps.core.permissions) via each ViewSet's
# `permission_code_map` + `get_permissions()` instead, matching the
# pattern every other module (e.g. Customers) already uses. These are
# kept only as thin, ready-to-use permission classes for any
# non-ViewSet view that might need a one-off check. They previously
# called `request.user.has_perm(...)`, which is Django's built-in
# ModelBackend-style permission check — this project's custom User
# model (apps.accounts.models.User) does not implement it against real
# permissions; `has_perm` there just returns `is_superuser`, so these
# classes silently denied every non-superuser regardless of role. Fixed
# to use the project's actual authorization primitive,
# `user.has_permission_code(code)`.


class IsSupplierManager(permissions.BasePermission):
    """
    Custom permission for supplier management operations.

    Users with this permission can create or update suppliers.
    """
    message = "You do not have permission to manage suppliers."

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        return user.has_permission_code('supplier.create') or \
            user.has_permission_code('supplier.update')


class CanVerifyDocuments(permissions.BasePermission):
    """
    Custom permission for verifying supplier documents.
    """
    message = "You do not have permission to verify supplier documents."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.has_permission_code('supplier.verify_document'))


class CanUnblockSuppliers(permissions.BasePermission):
    """
    High-privilege permission for unblocking suppliers.

    There is no separate "unblock" code in the Permission catalog
    (see apps.accounts.roles) — unblocking uses the same
    'supplier.block' code as blocking.
    """
    message = "You do not have permission to unblock suppliers."

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.has_permission_code('supplier.block'))
