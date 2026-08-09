from rest_framework import permissions


class IsSupplierManager(permissions.BasePermission):
    """
    Custom permission for supplier management operations.
    
    Users with this permission can create, update, and block suppliers.
    """
    message = "You do not have permission to manage suppliers."
    
    def has_permission(self, request, view):
        # Check if user has the required permission codename
        return request.user.has_perm('suppliers.add_supplier') or \
               request.user.has_perm('suppliers.change_supplier')


class CanVerifyDocuments(permissions.BasePermission):
    """
    Custom permission for verifying supplier documents.
    
    Only authorized users (e.g., Compliance Officers) can verify documents.
    """
    message = "You do not have permission to verify supplier documents."
    
    def has_permission(self, request, view):
        return request.user.has_perm('suppliers.verify_supplierdocument')


class CanUnblockSuppliers(permissions.BasePermission):
    """
    High-privilege permission for unblocking suppliers.
    
    Only managers or admins should have this permission.
    """
    message = "You do not have permission to unblock suppliers."
    
    def has_permission(self, request, view):
        return request.user.has_perm('suppliers.unblock_supplier')
