from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q, Count, Sum, Avg, Min, Max, Prefetch
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.core.permissions import IsSameOrganization, HasPermissionCode
from apps.suppliers.models import (
    MaterialCategory,
    SupplierCategory,
    Supplier,
    SupplierDocument,
    SupplierMaterial,
)
from apps.suppliers.serializers import (
    MaterialCategorySerializer,
    SupplierCategorySerializer,
    SupplierListSerializer,
    SupplierDetailSerializer,
    SupplierCreateUpdateSerializer,
    SupplierDocumentSerializer,
)


class MaterialCategoryViewSet(viewsets.ModelViewSet):
    """
    CRUD for Material Categories.
    
    Used to manage the lookup table of materials (Iron, Copper, etc.).
    These categories are organization-scoped but can be shared via parent relationships.
    """
    serializer_class = MaterialCategorySerializer
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'code', 'description']
    ordering_fields = ['name', 'code', 'created_at']
    
    def get_queryset(self):
        return MaterialCategory.objects.filter(
            organization=self.request.user.organization
        ).select_related('parent').prefetch_related('children')


class SupplierCategoryViewSet(viewsets.ModelViewSet):
    """
    CRUD for Supplier Categories.
    
    Allows businesses to create custom supplier classifications.
    """
    serializer_class = SupplierCategorySerializer
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'code', 'description']
    ordering_fields = ['name', 'created_at']
    
    def get_queryset(self):
        return SupplierCategory.objects.filter(
            organization=self.request.user.organization
        )


class SupplierViewSet(viewsets.ModelViewSet):
    """
    Main Supplier management ViewSet.
    
    Features:
    - List/Search/Filter suppliers
    - Create/Update/Delete (soft delete) suppliers
    - Block/Unblock suppliers
    - Upload/Manage documents
    - Analytics annotations
    
    Permissions:
    - supplier.view: List and retrieve
    - supplier.create: Create new suppliers
    - supplier.update: Update existing suppliers
    - supplier.delete: Soft delete suppliers
    - supplier.unblock: Unblock blocked suppliers (high privilege)
    """
    queryset = Supplier.objects.none()  # Set dynamically in get_queryset
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = [
        'supplier_code', 'company_name', 'contact_person',
        'mobile_primary', 'email', 'ntn_number', 'cnic'
    ]
    ordering_fields = [
        'company_name', 'supplier_code', 'created_at', 'rating',
        'current_balance', 'last_purchase_date'
    ]
    
    def get_serializer_class(self):
        if self.action == 'list':
            return SupplierListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return SupplierCreateUpdateSerializer
        return SupplierDetailSerializer
    
    def get_queryset(self):
        org = self.request.user.organization
        
        # Base queryset with organization filter
        queryset = Supplier.objects.filter(
            organization=org,
            is_deleted=False
        )
        
        # Optimize queries with select_related and prefetch_related
        queryset = queryset.select_related(
            'category', 'created_by', 'blocked_by'
        ).prefetch_related(
            Prefetch(
                'supplier_materials',
                queryset=SupplierMaterial.objects.select_related('material')
            ),
            Prefetch(
                'documents',
                queryset=SupplierDocument.objects.order_by('-created_at')[:5]
            )
        )
        
        # Filter by status
        status_param = self.request.query_params.get('status')
        if status_param:
            queryset = queryset.filter(status=status_param)
        
        # Filter by category
        category_param = self.request.query_params.get('category')
        if category_param:
            queryset = queryset.filter(category_id=category_param)
        
        # Filter by material type
        material_param = self.request.query_params.get('material')
        if material_param:
            queryset = queryset.filter(
                supplier_materials__material_id=material_param
            ).distinct()
        
        # Filter by city
        city_param = self.request.query_params.get('city')
        if city_param:
            queryset = queryset.filter(city__icontains=city_param)
        
        # Filter by rating (minimum rating)
        min_rating = self.request.query_params.get('min_rating')
        if min_rating:
            queryset = queryset.filter(rating__gte=float(min_rating))
        
        # Filter by credit limit exceeded
        credit_exceeded = self.request.query_params.get('credit_exceeded')
        if credit_exceeded == 'true':
            queryset = queryset.filter(
                current_balance__gt=F('credit_limit'),
                credit_limit__gt=0
            )
        
        return queryset.distinct().order_by('-created_at')
    
    def perform_create(self, serializer):
        """Create supplier with auto-generated code if not provided."""
        if not serializer.validated_data.get('supplier_code'):
            # Generate unique supplier code
            last_supplier = Supplier.objects.filter(
                organization=self.request.user.organization
            ).order_by('-created_at').first()
            
            if last_supplier:
                # Extract number from last code (e.g., SUP-2024-001 -> 001)
                import re
                match = re.search(r'(\d+)$', last_supplier.supplier_code)
                if match:
                    next_num = int(match.group(1)) + 1
                else:
                    next_num = 1
            else:
                next_num = 1
            
            year = timezone.now().year
            serializer.validated_data['supplier_code'] = f'SUP-{year}-{next_num:03d}'
        
        serializer.save()
    
    def perform_destroy(self, instance):
        """Soft delete instead of hard delete."""
        instance.soft_delete(user=self.request.user)
    
    @action(detail=True, methods=['post'])
    def block(self, request, pk=None):
        """
        Block a supplier.
        
        Requires 'supplier.update' permission.
        Blocked suppliers cannot create new purchase orders.
        """
        supplier = self.get_object()
        
        if supplier.status == 'blocked':
            return Response(
                {'detail': _('Supplier is already blocked.')},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        reason = request.data.get('reason', '')
        if not reason:
            return Response(
                {'detail': _('Blocking reason is required.')},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        supplier.block(user=request.user, reason=reason)
        
        return Response({
            'detail': _('Supplier blocked successfully.'),
            'status': supplier.status,
            'blocked_at': supplier.blocked_at,
            'blocked_by': supplier.blocked_by.get_full_name() if supplier.blocked_by else None
        })
    
    @action(detail=True, methods=['post'])
    def unblock(self, request, pk=None):
        """
        Unblock a supplier.
        
        Requires 'supplier.unblock' permission (high privilege).
        """
        # Check for special unblock permission
        if not request.user.has_perm('suppliers.unblock_supplier'):
            return Response(
                {'detail': _('You do not have permission to unblock suppliers.')},
                status=status.HTTP_403_FORBIDDEN
            )
        
        supplier = self.get_object()
        
        if supplier.status != 'blocked':
            return Response(
                {'detail': _('Supplier is not blocked.')},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        supplier.unblock()
        
        return Response({
            'detail': _('Supplier unblocked successfully.'),
            'status': supplier.status
        })
    
    @action(detail=True, methods=['get'])
    def analytics(self, request, pk=None):
        """
        Get detailed analytics for a supplier.
        
        Returns aggregated data about purchases, payments, and performance.
        Note: Actual implementation requires Purchases and Payments modules.
        """
        supplier = self.get_object()
        
        # Placeholder analytics - will be populated when Purchases module exists
        analytics = {
            'supplier_code': supplier.supplier_code,
            'company_name': supplier.company_name,
            'total_purchases': 0.00,  # Will sum from PurchaseOrders
            'total_quantity_kg': 0.00,  # Will sum from GoodsReceipts
            'total_paid': 0.00,  # Will sum from Payments
            'outstanding_balance': float(supplier.current_balance),
            'last_purchase_date': None,  # Will get max from PurchaseOrders
            'last_payment_date': None,  # Will get max from Payments
            'average_purchase_value': 0.00,
            'transaction_count': 0,  # Will count PurchaseOrders + Payments
            'rejection_rate': 0.00,  # Will calculate from QualityInspections
        }
        
        return Response(analytics)
    
    @action(detail=True, methods=['get'])
    def ledger(self, request, pk=None):
        """
        Get supplier ledger (Khata) entries.
        
        Returns debit/credit transactions for this supplier.
        Note: Requires Ledger/Payments module implementation.
        """
        supplier = self.get_object()
        
        # Placeholder - will integrate with Ledger module
        ledger_entries = []
        
        return Response({
            'supplier': {
                'id': str(supplier.id),
                'name': supplier.company_name,
                'current_balance': float(supplier.current_balance)
            },
            'entries': ledger_entries,
            'pagination': {
                'count': 0,
                'next': None,
                'previous': None
            }
        })


class SupplierDocumentViewSet(viewsets.ModelViewSet):
    """
    CRUD for Supplier Documents/Attachments.
    
    Handles file uploads, verification, and expiry tracking.
    """
    serializer_class = SupplierDocumentSerializer
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    
    def get_queryset(self):
        org = self.request.user.organization
        supplier_id = self.request.query_params.get('supplier')
        
        queryset = SupplierDocument.objects.filter(
            supplier__organization=org
        ).select_related('supplier', 'verified_by')
        
        if supplier_id:
            queryset = queryset.filter(supplier_id=supplier_id)
        
        return queryset.order_by('-created_at')
    
    def perform_create(self, serializer):
        """Attach supplier from URL or data."""
        supplier_id = self.request.data.get('supplier')
        if supplier_id:
            supplier = Supplier.objects.get(
                id=supplier_id,
                organization=self.request.user.organization
            )
            serializer.save(supplier=supplier)
        else:
            serializer.save()
    
    @action(detail=True, methods=['post'])
    def verify(self, request, pk=None):
        """
        Mark a document as verified.
        
        Requires 'supplier.verify_document' permission.
        """
        document = self.get_object()
        
        if not request.user.has_perm('suppliers.verify_supplierdocument'):
            return Response(
                {'detail': _('You do not have permission to verify documents.')},
                status=status.HTTP_403_FORBIDDEN
            )
        
        document.verified_by = request.user
        document.verified_at = timezone.now()
        document.save(update_fields=['verified_by', 'verified_at', 'updated_at'])
        
        return Response({
            'detail': _('Document verified successfully.'),
            'verified_by': request.user.get_full_name(),
            'verified_at': document.verified_at
        })
