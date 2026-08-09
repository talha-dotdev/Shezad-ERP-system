from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone

from apps.suppliers.models import (
    MaterialCategory,
    SupplierCategory,
    Supplier,
    SupplierDocument,
    SupplierMaterial,
)


@admin.register(MaterialCategory)
class MaterialCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'is_active', 'parent', 'organization']
    list_filter = ['is_active', 'organization']
    search_fields = ['name', 'code', 'description']
    ordering = ['name']
    raw_id_fields = ['parent', 'organization']


@admin.register(SupplierCategory)
class SupplierCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'is_active', 'organization']
    list_filter = ['is_active', 'organization']
    search_fields = ['name', 'code', 'description']
    ordering = ['name']


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = [
        'supplier_code', 'company_name', 'contact_person', 
        'mobile_primary', 'category', 'status', 'rating',
        'current_balance', 'credit_limit', 'city', 'created_at'
    ]
    list_filter = [
        'status', 'is_deleted', 'category', 'business_type',
        'contract_type', 'organization', 'created_at'
    ]
    search_fields = [
        'supplier_code', 'company_name', 'contact_person',
        'mobile_primary', 'email', 'ntn_number', 'cnic'
    ]
    readonly_fields = [
        'supplier_code', 'created_by', 'created_at', 'updated_at',
        'blocked_by', 'blocked_at'
    ]
    ordering = ['-created_at']
    raw_id_fields = ['organization', 'created_by', 'blocked_by', 'category']
    date_hierarchy = 'created_at'
    
    fieldsets = (
        ('Basic Information', {
            'fields': (
                'supplier_code', 'company_name', 'contact_person',
                'mobile_primary', 'mobile_whatsapp', 'email'
            )
        }),
        ('Tax & Compliance', {
            'fields': (
                'ntn_number', 'cnic', 'business_type', 'category', 'status'
            )
        }),
        ('Blocking Information', {
            'fields': ('blocked_reason', 'blocked_by', 'blocked_at'),
            'classes': ('collapse',)
        }),
        ('Rating & Performance', {
            'fields': ('rating', 'preferred_material_grade')
        }),
        ('Financial Information', {
            'fields': (
                'credit_limit', 'opening_balance', 'current_balance',
                'payment_terms_days', 'preferred_payment_method',
                'bank_name', 'bank_account_no', 'iban', 'preferred_currency',
                'is_tax_deductible', 'tax_rate'
            )
        }),
        ('Iron Scrap Specific', {
            'fields': (
                'transport_charge_policy', 'default_transporter', 'vehicle_number',
                'weighbridge_preference', 'avg_moisture_deduction',
                'quality_notes', 'contract_type', 'license_number'
            )
        }),
        ('Address', {
            'fields': (
                'country', 'province', 'city', 'postal_code',
                'full_address', 'pickup_location'
            )
        }),
        ('Internal Notes', {
            'fields': ('internal_notes', 'remarks'),
            'classes': ('collapse',)
        }),
        ('Audit', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    actions = ['block_suppliers', 'unblock_suppliers', 'export_suppliers']
    
    def block_suppliers(self, request, queryset):
        """Bulk action to block suppliers."""
        updated = 0
        for supplier in queryset:
            if supplier.status != 'blocked':
                supplier.block(user=request.user, reason='Bulk blocked via admin')
                updated += 1
        self.message_user(request, f'{updated} suppliers blocked successfully.')
    block_suppliers.short_description = "Block selected suppliers"
    
    def unblock_suppliers(self, request, queryset):
        """Bulk action to unblock suppliers."""
        updated = 0
        for supplier in queryset:
            if supplier.status == 'blocked':
                supplier.unblock()
                updated += 1
        self.message_user(request, f'{updated} suppliers unblocked successfully.')
    unblock_suppliers.short_description = "Unblock selected suppliers"
    
    def export_suppliers(self, request, queryset):
        """Export suppliers to CSV (placeholder)."""
        # TODO: Implement actual CSV export
        self.message_user(request, f'Exporting {queryset.count()} suppliers...')
    export_suppliers.short_description = "Export selected suppliers to CSV"


@admin.register(SupplierDocument)
class SupplierDocumentAdmin(admin.ModelAdmin):
    list_display = [
        'supplier', 'document_type', 'file', 'expiry_date',
        'verified_by', 'verified_at', 'is_expired_indicator', 'created_at'
    ]
    list_filter = ['document_type', 'verified_at', 'expiry_date', 'organization']
    search_fields = ['supplier__company_name', 'remarks']
    readonly_fields = ['verified_by', 'verified_at', 'created_at', 'updated_at']
    ordering = ['-created_at']
    raw_id_fields = ['supplier', 'verified_by']
    date_hierarchy = 'created_at'
    
    def is_expired_indicator(self, obj):
        if obj.expiry_date and obj.expiry_date < timezone.now().date():
            return format_html('<span style="color: red;">⚠ Expired</span>')
        elif obj.expiry_date:
            days_left = (obj.expiry_date - timezone.now().date()).days
            if days_left <= 30:
                return format_html('<span style="color: orange;">⚠ Expiring Soon ({})</span>', days_left)
        return format_html('<span style="color: green;">✓ Valid</span>')
    is_expired_indicator.short_description = "Status"
    
    actions = ['verify_documents', 'mark_expired']
    
    def verify_documents(self, request, queryset):
        """Bulk verify documents."""
        updated = 0
        for doc in queryset.filter(verified_by__isnull=True):
            doc.verified_by = request.user
            doc.verified_at = timezone.now()
            doc.save(update_fields=['verified_by', 'verified_at'])
            updated += 1
        self.message_user(request, f'{updated} documents verified.')
    verify_documents.short_description = "Verify selected documents"


@admin.register(SupplierMaterial)
class SupplierMaterialAdmin(admin.ModelAdmin):
    list_display = ['supplier', 'material', 'is_primary', 'quality_grade', 'estimated_monthly_volume']
    list_filter = ['is_primary', 'quality_grade', 'organization']
    search_fields = ['supplier__company_name', 'material__name']
    ordering = ['supplier', '-is_primary']
    raw_id_fields = ['supplier', 'material']
