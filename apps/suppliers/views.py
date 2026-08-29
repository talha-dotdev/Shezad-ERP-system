from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Q, Count, Sum, Avg, Min, Max, Prefetch, F
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.core.pagination import StandardResultsPagination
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
    pagination_class = StandardResultsPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'code', 'description']
    ordering_fields = ['name', 'code', 'created_at']
    ordering = ['name']

    # Material categories are a lookup table under the Suppliers module —
    # gated by the same supplier.* codes rather than inventing new ones,
    # matching how the Supplier module's other lookup (SupplierCategory)
    # is scoped below.
    permission_code_map = {
        'list': 'supplier.view',
        'retrieve': 'supplier.view',
        'create': 'supplier.create',
        'update': 'supplier.update',
        'partial_update': 'supplier.update',
        'destroy': 'supplier.delete',
    }

    def get_permissions(self):
        # HasPermissionCode (apps.core.permissions) reads
        # `view.required_permission_code`; without this, no code is set
        # and the permission class falls back to "must be authenticated"
        # only, letting any signed-in user manage lookup data regardless
        # of role. Set it per-action here, same pattern as CustomerViewSet.
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()
    def perform_create(self, serializer):
        serializer.save(
        organization=self.request.user.organization
    )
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
    pagination_class = StandardResultsPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'code', 'description']
    ordering_fields = ['name', 'created_at']
    ordering = ['name']

    permission_code_map = {
        'list': 'supplier.view',
        'retrieve': 'supplier.view',
        'create': 'supplier.create',
        'update': 'supplier.update',
        'partial_update': 'supplier.update',
        'destroy': 'supplier.delete',
    }

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()
    def perform_create(self, serializer):
        serializer.save(
        organization=self.request.user.organization
    )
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
    pagination_class = StandardResultsPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = [
        'supplier_code', 'company_name', 'contact_person',
        'mobile_primary', 'email', 'ntn_number', 'cnic'
    ]
    ordering_fields = [
        'company_name', 'supplier_code', 'created_at', 'rating',
        'current_balance'
    ]
    ordering = ['-created_at']

    # Required permission code per action/custom-action. HasPermissionCode
    # reads `view.required_permission_code`; without this map every action
    # (including the block/unblock/verify custom actions below) silently
    # fell back to "must be authenticated" only, so ANY signed-in user —
    # regardless of role — could create, edit, delete or block suppliers.
    permission_code_map = {
        'list': 'supplier.view',
        'retrieve': 'supplier.view',
        'create': 'supplier.create',
        'update': 'supplier.update',
        'partial_update': 'supplier.update',
        'destroy': 'supplier.delete',
        'restore': 'supplier.delete',
        'block': 'supplier.block',
        'unblock': 'supplier.block',
        'analytics': 'supplier.view',
        'ledger': 'supplier.view',
        'stats': 'supplier.view',
    }

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == 'list':
            return SupplierListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return SupplierCreateUpdateSerializer
        return SupplierDetailSerializer
    
    def get_queryset(self):
        org = self.request.user.organization

        # Base queryset — org-scoped only. Soft-delete filtering used to be
        # applied unconditionally here (`is_deleted=False` baked into the
        # base queryset), which meant archived suppliers could never be
        # reached by ID at all: not via `retrieve`, and critically not via
        # `restore` either, since DRF's get_object() -> get_queryset() ->
        # 404s on anything filtered out here. The "Restore" button was
        # therefore calling an endpoint that could never succeed. Fixed to
        # match CustomerViewSet.get_queryset's pattern: only the `list`
        # action applies the is_deleted/archived filtering below: detail
        # actions (retrieve/update/destroy/restore/block/unblock/analytics)
        # always see the full org-scoped queryset regardless of archive
        # state, exactly like Customers does for the same reason.
        queryset = Supplier.objects.filter(organization=org)

        # Optimize queries with select_related and prefetch_related.
        # 'documents' used to be prefetched here unconditionally with a
        # sliced queryset (`[:5]`) — Django cannot attach the required
        # join filter to an already-sliced queryset, so this raised
        # "Cannot filter a query once a slice has been taken" on every
        # single list request (verified by actually exercising this view
        # end-to-end, not just reading the code). It's also completely
        # unused work for `list`: SupplierListSerializer never includes
        # a `documents` field — only SupplierDetailSerializer does — so
        # it's now only prefetched (unsliced; a supplier's document count
        # is small enough not to need capping) for non-list actions.
        queryset = queryset.select_related(
            'category', 'created_by', 'blocked_by'
        ).prefetch_related(
            Prefetch(
                'supplier_materials',
                queryset=SupplierMaterial.objects.select_related('material')
            ),
        )
        if self.action != 'list':
            queryset = queryset.prefetch_related(
                Prefetch(
                    'documents',
                    queryset=SupplierDocument.objects.order_by('-created_at')
                )
            )

        if self.action != 'list':
            return queryset.distinct()

        # Archived vs active — a separate boolean param from `status`
        # below, since Supplier.status (active/inactive/blocked) is an
        # unrelated field from the soft-delete flag. Accepts "true"/"1"
        # for the archived view; anything else (including absent) means
        # the normal active list, matching every other list default in
        # this project.
        archived_param = (self.request.query_params.get('archived') or '').lower()
        if archived_param in ('true', '1'):
            queryset = queryset.filter(is_deleted=True)
        else:
            queryset = queryset.filter(is_deleted=False)

        # Walk-in suppliers (apps.purchases' inline "Walk-in Supplier" flow)
        # are real Supplier rows — needed for payable/balance tracking on
        # their purchase — but aren't meant to clutter the main Suppliers
        # directory a business owner actually manages day to day. List-only;
        # retrieve/update/etc. already returned above this point untouched,
        # so a Purchase's supplier info still loads normally by ID.
        queryset = queryset.filter(is_walk_in=False)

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
        # supplier_code generation lives entirely in Supplier.save() now
        # (see models.py's _next_supplier_code) — this override used to
        # duplicate that logic with its own, buggier generator: it
        # ordered by `-created_at` (not the actual code number, so it
        # could pick a lower-numbered code as "last" and collide) and
        # included soft-deleted suppliers in that lookup. Since
        # SupplierCreateUpdateSerializer no longer even accepts
        # `supplier_code` as an input field, this branch always ran and
        # silently overrode the model's own correct generator on every
        # single create. Removed — serializer.save() now reaches
        # Supplier.save() with an empty code, which generates it safely
        # under a select_for_update transaction.
        serializer.save()
    
    def perform_destroy(self, instance):
        """Soft delete instead of hard delete."""
        instance.soft_delete(user=self.request.user)

    @action(detail=True, methods=['post'])
    def restore(self, request, pk=None):
        """
        Restore a soft-deleted (archived) supplier.

        Requires 'supplier.delete' permission, mirroring the Customers
        module's restore action (archive/restore are treated as the same
        permission — whoever can archive can also undo it).
        """
        supplier = self.get_object()
        supplier.is_deleted = False
        supplier.deleted_at = None
        supplier.deleted_by = None
        supplier.save(update_fields=['is_deleted', 'deleted_at', 'deleted_by', 'updated_at'])
        return Response(SupplierDetailSerializer(supplier).data)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """
        Supplier module dashboard/overview statistics.

        Returns organization-scoped counts and balances only — no
        analytics that depend on the not-yet-built Purchases/Payments
        modules (see `analytics` action below for those placeholders).
        """
        org = request.user.organization
        base_qs = Supplier.objects.filter(organization=org)
        active_qs = base_qs.filter(is_deleted=False)

        counts = active_qs.aggregate(
            total=Count('id'),
            active=Count('id', filter=Q(status='active')),
            inactive=Count('id', filter=Q(status='inactive')),
            blocked=Count('id', filter=Q(status='blocked')),
            outstanding_balance=Sum('current_balance'),
            with_outstanding=Count('id', filter=Q(current_balance__gt=0)),
        )
        archived = base_qs.filter(is_deleted=True).count()
        recent = active_qs.order_by('-created_at')[:5]

        return Response({
            'total_suppliers': counts['total'] or 0,
            'active_suppliers': counts['active'] or 0,
            'inactive_suppliers': counts['inactive'] or 0,
            'blocked_suppliers': counts['blocked'] or 0,
            'archived_suppliers': archived,
            'total_outstanding_balance': float(counts['outstanding_balance'] or 0),
            'suppliers_with_outstanding_payments': counts['with_outstanding'] or 0,
            'recently_added': SupplierListSerializer(recent, many=True).data,
        })

    @action(detail=True, methods=['post'])
    def block(self, request, pk=None):
        """
        Block a supplier.

        Requires 'supplier.block' permission (see `permission_code_map`).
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
            'blocked_by': supplier.blocked_by.full_name if supplier.blocked_by else None
        })
    
    @action(detail=True, methods=['post'])
    def unblock(self, request, pk=None):
        """
        Unblock a supplier.

        Requires 'supplier.block' permission (same code as blocking —
        there's no separate "unblock" code in the Permission catalog,
        see apps.accounts.roles). Enforced by `permission_code_map`
        above via HasPermissionCode; the old `request.user.has_perm(...)`
        check that used to live here was Django's built-in ModelBackend
        permission system, which this project's custom User model does
        not implement (`has_perm` just returns `is_superuser` — see
        apps.accounts.models.User) — so it silently denied every
        non-superuser regardless of their actual role permissions.
        """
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
    pagination_class = StandardResultsPagination

    permission_code_map = {
        'list': 'supplier.view',
        'retrieve': 'supplier.view',
        'create': 'supplier.update',
        'update': 'supplier.update',
        'partial_update': 'supplier.update',
        'destroy': 'supplier.update',
        'verify': 'supplier.verify_document',
    }

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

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
        """Attach supplier and organization to the uploaded document."""
        supplier_id = self.request.data.get('supplier')

        if not supplier_id:
            raise serializers.ValidationError({
                'supplier': _('Supplier is required.')
            })

        supplier = Supplier.objects.filter(
            id=supplier_id,
            organization=self.request.user.organization,
            is_deleted=False
        ).first()

        if not supplier:
            raise serializers.ValidationError({
                'supplier': _('Supplier not found.')
            })

        serializer.save(
            supplier=supplier,
            organization=self.request.user.organization
        )

    
    @action(detail=True, methods=['post'])
    def verify(self, request, pk=None):
        """
        Mark a document as verified.

        Requires 'supplier.verify_document' permission — enforced via
        `permission_code_map`/HasPermissionCode above, same fix as
        SupplierViewSet.unblock (the old has_perm() check here always
        denied non-superusers; see that action's docstring for why).
        """
        document = self.get_object()
        document.verified_by = request.user
        document.verified_at = timezone.now()
        document.save(update_fields=['verified_by', 'verified_at', 'updated_at'])
        
        return Response({
            'detail': _('Document verified successfully.'),
            'verified_by': request.user.full_name,
            'verified_at': document.verified_at
        })
