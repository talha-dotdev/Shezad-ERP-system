from rest_framework import serializers
from django.utils.translation import gettext_lazy as _

from apps.core.models import Warehouse
from apps.suppliers.models import (
    MaterialCategory,
    SupplierCategory,
    Supplier,
    SupplierDocument,
    SupplierMaterial,
)


class MaterialCategorySerializer(serializers.ModelSerializer):
    """Serializer for MaterialCategory lookup."""
    
    class Meta:
        model = MaterialCategory
        fields = [
            'id', 'name', 'code', 'description', 'is_active', 'parent',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class SupplierCategorySerializer(serializers.ModelSerializer):
    """Serializer for SupplierCategory lookup."""
    
    class Meta:
        model = SupplierCategory
        fields = [
            'id', 'name', 'code', 'description', 'is_active',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class SupplierMaterialSerializer(serializers.ModelSerializer):
    """Serializer for Supplier-ManyToMany-Through relationship."""
    material_name = serializers.CharField(source='material.name', read_only=True)
    material_code = serializers.CharField(source='material.code', read_only=True)
    
    class Meta:
        model = SupplierMaterial
        fields = [
            'id', 'material', 'material_name', 'material_code',
            'is_primary', 'estimated_monthly_volume', 'quality_grade',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class SupplierDocumentSerializer(serializers.ModelSerializer):
    """Serializer for Supplier Documents/Attachments."""
    document_type_display = serializers.CharField(
        source='get_document_type_display', 
        read_only=True
    )
    file_size = serializers.SerializerMethodField()
    is_expired = serializers.SerializerMethodField()
    
    class Meta:
        model = SupplierDocument
        fields = [
            'id', 'supplier', 'document_type', 'document_type_display',
            'file', 'file_size', 'expiry_date', 'is_expired',
            'verified_by', 'verified_at', 'notes',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'verified_by', 'verified_at', 'created_at', 'updated_at']
    
    def get_file_size(self, obj):
        if obj.file and hasattr(obj.file, 'size'):
            size_bytes = obj.file.size
            if size_bytes < 1024:
                return f"{size_bytes} B"
            elif size_bytes < 1024 * 1024:
                return f"{size_bytes / 1024:.1f} KB"
            else:
                return f"{size_bytes / (1024 * 1024):.1f} MB"
        return None
    
    def get_is_expired(self, obj):
        if obj.expiry_date:
            from django.utils import timezone
            return obj.expiry_date < timezone.now().date()
        return False


class SupplierListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for supplier list view."""
    category_name = serializers.CharField(source='category.name', read_only=True)
    primary_materials = serializers.SerializerMethodField()
    created_by_name = serializers.CharField(source='created_by.full_name', read_only=True)
    is_blocked = serializers.SerializerMethodField()
    
    class Meta:
        model = Supplier
        fields = [
            'id', 'supplier_code', 'company_name', 'contact_person',
            'mobile_primary', 'email', 'category', 'category_name',
            'status', 'is_blocked', 'is_deleted', 'rating', 'current_balance',
            'credit_limit', 'city', 'country', 'primary_materials',
            'created_by', 'created_by_name', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'created_by', 'is_deleted']
    
    def get_is_blocked(self, obj):
        return obj.status == 'blocked'
    
    def get_primary_materials(self, obj):
        # `.filter(...)` on a related manager always issues a fresh query
        # and ignores any prefetch_related cache — only `.all()` benefits
        # from it. Since SupplierViewSet.get_queryset() already prefetches
        # 'supplier_materials' for the list, filtering in Python here
        # (instead of obj.supplier_materials.filter(is_primary=True))
        # actually uses that prefetch, turning what was an extra query
        # per supplier in the list (N+1) into zero extra queries.
        primary_mats = [sm for sm in obj.supplier_materials.all() if sm.is_primary]
        return [
            {'name': sm.material.name, 'code': sm.material.code}
            for sm in primary_mats[:3]  # Limit to 3
        ]


class SupplierDetailSerializer(serializers.ModelSerializer):
    """Full serializer for supplier detail view."""
    category_name = serializers.CharField(source='category.name', read_only=True)
    materials_list = SupplierMaterialSerializer(
        source='supplier_materials', 
        many=True, 
        read_only=True
    )
    documents = SupplierDocumentSerializer(many=True, read_only=True)
    created_by_name = serializers.CharField(source='created_by.full_name', read_only=True)
    blocked_by_name = serializers.CharField(source='blocked_by.full_name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    business_type_display = serializers.CharField(source='get_business_type_display', read_only=True)
    transport_charge_policy_display = serializers.CharField(
        source='get_transport_charge_policy_display', 
        read_only=True
    )
    weighbridge_preference_display = serializers.CharField(
        source='get_weighbridge_preference_display', 
        read_only=True
    )
    contract_type_display = serializers.CharField(
        source='get_contract_type_display', 
        read_only=True
    )
    preferred_payment_method_display = serializers.CharField(
        source='get_preferred_payment_method_display', 
        read_only=True
    )
    
    # Analytics (would be populated via annotations in ViewSet)
    total_purchases = serializers.DecimalField(
        max_digits=15, decimal_places=2, read_only=True, default=0.00
    )
    total_quantity_kg = serializers.DecimalField(
        max_digits=15, decimal_places=2, read_only=True, default=0.00
    )
    last_purchase_date = serializers.DateTimeField(read_only=True)
    transaction_count = serializers.IntegerField(read_only=True, default=0)
    
    class Meta:
        model = Supplier
        fields = [
            # Basic Info
            'id', 'supplier_code', 'company_name', 'contact_person',
            'is_deleted', 'deleted_at', 'is_walk_in',
            'mobile_primary', 'mobile_whatsapp', 'email',
            
            # Tax & Compliance
            'ntn_number', 'cnic', 'business_type', 'business_type_display',
            'category', 'category_name', 'status', 'status_display',
            
            # Blocking Info
            'blocked_reason', 'blocked_by', 'blocked_by_name', 'blocked_at',
            
            # Rating & Performance
            'rating', 'preferred_material_grade',
            
            # Financial
            'credit_limit', 'opening_balance', 'current_balance',
            'payment_terms_days', 'preferred_payment_method',
            'preferred_payment_method_display', 'bank_name',
            'bank_account_no', 'iban', 'preferred_currency',
            'is_tax_deductible', 'tax_rate',
            
            # Iron Scrap Specific
            'transport_charge_policy', 'transport_charge_policy_display',
            'default_transporter', 'vehicle_number',
            'weighbridge_preference', 'weighbridge_preference_display',
            'avg_moisture_deduction', 'quality_notes',
            'contract_type', 'contract_type_display', 'license_number',
            
            # Address
            'country', 'province', 'city', 'postal_code', 'full_address',
            'pickup_location',
            
            # Internal
            'internal_notes', 'remarks',
            
            # Relations
            'materials_list', 'documents',
            
            # Audit
            'created_by', 'created_by_name', 'created_at', 'updated_at',
            
            # Analytics (populated via annotations)
            'total_purchases', 'total_quantity_kg', 'last_purchase_date',
            'transaction_count',
        ]
        read_only_fields = [
            'id', 'created_at', 'updated_at', 'created_by',
            'is_deleted', 'deleted_at', 'is_walk_in',
        ]


class SupplierCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating suppliers with nested data."""
    materials_data = SupplierMaterialSerializer(many=True, required=False)
    
    class Meta:
        model = Supplier
        fields = [
            # 'id' is read-only here so the create response includes it —
            # without this, SupplierFormPage.jsx's post-create
            # navigate(`/suppliers/${saved.id}`) was landing on
            # "/suppliers/undefined" (this serializer's response had no
            # 'id' key at all), and SupplierDetailPage would then request
            # GET /suppliers/suppliers/undefined/. Customers doesn't hit
            # this because it uses one serializer for both create and
            # retrieve; Suppliers split them, so 'id' has to be added
            # back explicitly on this one.
            'id',

            # Basic Info — supplier_code intentionally excluded: it is
            # generated in Supplier.save() (see models.py), the same
            # pattern as Customer.customer_code, so the create form never
            # has to ask for it and can't collide with another supplier.
            'company_name', 'contact_person',
            'mobile_primary', 'mobile_whatsapp', 'email',

            # True only when created inline from a Purchase's "Walk-in
            # Supplier" flow — see Supplier.is_walk_in's help_text.
            # Defaults to False; the normal Supplier create/edit form
            # never sends this.
            'is_walk_in',
            
            # Tax & Compliance
            'ntn_number', 'cnic', 'business_type',
            'category', 'status',
            
            # Blocking Info (only for unblock/block operations)
            'blocked_reason',
            
            # Rating & Performance
            'rating', 'preferred_material_grade',
            
            # Financial
            'credit_limit', 'opening_balance', 'current_balance',
            'payment_terms_days', 'preferred_payment_method',
            'bank_name', 'bank_account_no', 'iban', 'preferred_currency',
            'is_tax_deductible', 'tax_rate',
            
            # Iron Scrap Specific
            'transport_charge_policy', 'default_transporter', 'vehicle_number',
            'weighbridge_preference', 'avg_moisture_deduction',
            'quality_notes', 'contract_type', 'license_number',
            
            # Address
            'country', 'province', 'city', 'postal_code', 'full_address',
            'pickup_location',
            
            # Internal
            'internal_notes', 'remarks',
            
            # Nested materials
            'materials_data',
        ]
    
    def validate_mobile_primary(self, value):
        """Ensure mobile number is unique per organization for active suppliers."""
        request = self.context.get('request')
        if request and hasattr(request, 'user') and hasattr(request.user, 'organization'):
            org = request.user.organization
            supplier_id = self.instance.id if self.instance else None
            
            exists = Supplier.objects.filter(
                organization=org,
                mobile_primary=value,
                status='active',
                is_deleted=False
            ).exclude(id=supplier_id).exists()
            
            if exists:
                raise serializers.ValidationError(
                    _("This mobile number is already registered to another active supplier.")
                )
        return value
    
    def validate_credit_limit(self, value):
        """Ensure credit limit is non-negative."""
        if value < 0:
            raise serializers.ValidationError(_("Credit limit cannot be negative."))
        return value

    def validate_status(self, value):
        """
        Block/unblock must go through Supplier.block()/unblock() (wired to
        the 'block'/'unblock' actions in SupplierViewSet, gated by the
        'supplier.block' permission) so blocked_by/blocked_reason/blocked_at
        are always set correctly. Without this check, anyone with the much
        more common 'supplier.update' permission could PATCH status:
        "blocked" directly through this same serializer — silently
        bypassing the reason requirement, the audit trail, and the
        block-specific permission check.
        """
        current_status = self.instance.status if self.instance else None
        if value == 'blocked' and current_status != 'blocked':
            raise serializers.ValidationError(
                _("Use the 'Block' action to block a supplier — it records who blocked them, when, and why.")
            )
        if current_status == 'blocked' and value != 'blocked':
            raise serializers.ValidationError(
                _("Use the 'Unblock' action to reactivate a blocked supplier.")
            )
        return value
    
    def create(self, validated_data):
        """Create supplier with nested materials."""
        materials_data = validated_data.pop('materials_data', [])
        request = self.context.get('request')
        
        # Set organization and created_by
        if request and hasattr(request, 'user'):
            validated_data['organization'] = request.user.organization
            validated_data['created_by'] = request.user
        
        supplier = super().create(validated_data)
        
        # Create materials relationships
        for mat_data in materials_data:
            SupplierMaterial.objects.create(
                supplier=supplier,
                organization=supplier.organization,
                **mat_data
            )
        
        return supplier
    
    def update(self, instance, validated_data):
        """Update supplier with nested materials."""
        materials_data = validated_data.pop('materials_data', None)
        
        supplier = super().update(instance, validated_data)
        
        # Update materials if provided
        if materials_data is not None:
            # Delete existing materials
            supplier.supplier_materials.all().delete()
            
            # Create new ones
            for mat_data in materials_data:
                SupplierMaterial.objects.create(
                    supplier=supplier,
                    organization=supplier.organization,
                    **mat_data
                )
        
        return supplier
