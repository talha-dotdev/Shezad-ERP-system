from django.db import models, transaction
from django.utils.translation import gettext_lazy as _

from apps.core.models import UUIDModel, TimeStampedModel, OrganizationScopedModel, SoftDeleteModel

SUPPLIER_CODE_PREFIX = "SUP-"


def _next_supplier_code(organization_id):
    """
    Next sequential supplier_code for an organization, e.g. "SUP-0001".

    Mirrors apps.customers.models._next_customer_code (same
    select_for_update-inside-atomic-transaction approach), with one
    deliberate difference: the numeric-suffix filtering happens in
    Python, not via a DB-level Cast(Substr(...), IntegerField()).

    Why: supplier_code used to be a manually-typed field (see below),
    so some existing rows don't match the "SUP-<digits>" pattern this
    function generates — e.g. a manually-entered "SUP-2026-002". A
    DB-level Cast on that row's suffix ("2026-002") raises
    InvalidTextRepresentation and crashes the query outright, which
    means EVERY future supplier creation would 500 until that one
    legacy row was manually fixed. Filtering in Python instead means a
    malformed legacy code is just skipped when computing the next
    number, not a standing landmine for every subsequent insert.

    Added because Supplier.supplier_code was previously a required,
    manually-typed field on SupplierCreateUpdateSerializer — unlike
    every other coded entity in this project (Customer), which
    auto-generates its code server-side. That inconsistency is what
    the previous Supplier form was hitting: no code = required-field
    validation error with no field in the UI to satisfy it.
    """
    prefix_len = len(SUPPLIER_CODE_PREFIX)
    existing_codes = (
        Supplier.objects.select_for_update()
        .filter(organization_id=organization_id, supplier_code__startswith=SUPPLIER_CODE_PREFIX)
        .values_list("supplier_code", flat=True)
    )
    numbers = [
        int(suffix) for suffix in (code[prefix_len:] for code in existing_codes) if suffix.isdigit()
    ]
    next_number = (max(numbers) if numbers else 0) + 1
    return f"{SUPPLIER_CODE_PREFIX}{next_number:04d}"


class MaterialCategory(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Master list of material types (Iron, Copper, Brass, etc.).
    Serves as the foundation for Inventory Items and Supplier Specializations.
    
    Justification:
    - Provides a standardized lookup for materials across Purchases, Inventory, and Suppliers
    - Allows hierarchical categorization (e.g., Non-Ferrous → Copper)
    - Enables filtering suppliers by what they actually supply
    - Future-proof for Inventory module item master
    """
    name = models.CharField(
        max_length=100,
        help_text=_("Name of the material category (e.g., Copper, HMS Steel)")
    )
    code = models.CharField(
        max_length=20,
        unique=True,
        help_text=_("Global unique code for easy integration (e.g., COPPER, HMS1)")
    )
    description = models.TextField(
        blank=True,
        help_text=_("Detailed description of the material grade/specifications")
    )
    is_active = models.BooleanField(
        default=True,
        help_text=_("Inactive categories cannot be assigned to new suppliers")
    )
    
    # Hierarchical support (e.g., Parent: "Non-Ferrous", Child: "Copper")
    parent = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='children',
        limit_choices_to={'is_active': True},
        help_text=_("Parent category for hierarchical organization")
    )

    class Meta:
        ordering = ['name']
        verbose_name = _("Material Category")
        verbose_name_plural = _("Material Categories")
        indexes = [
            models.Index(fields=['code']),
            models.Index(fields=['is_active']),
        ]

    def __str__(self):
        return f"{self.name} ({self.code})"


class SupplierCategory(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Customizable categories for suppliers (e.g., "Factory Direct", "Local Collector").
    Allows businesses to segment suppliers based on their specific operational needs.
    
    Justification:
    - Different from MaterialCategory; this is about business relationship type
    - Enables custom segmentation per organization
    - Used for reporting and filtering in procurement workflows
    """
    name = models.CharField(
        max_length=100,
        help_text=_("Category name (e.g., Factory Direct, Local Collector)")
    )
    code = models.CharField(
        max_length=20,
        help_text=_("Short code for internal reference")
    )
    description = models.TextField(
        blank=True,
        help_text=_("Description of this supplier category")
    )
    is_active = models.BooleanField(
        default=True,
        help_text=_("Inactive categories cannot be assigned to new suppliers")
    )

    class Meta:
        ordering = ['name']
        verbose_name = _("Supplier Category")
        verbose_name_plural = _("Supplier Categories")
        constraints = [
            models.UniqueConstraint(
                fields=['organization', 'code'],
                name='uniq_supplier_category_code_per_org'
            )
        ]
        indexes = [
            models.Index(fields=['is_active']),
        ]

    def __str__(self):
        return self.name


class Supplier(UUIDModel, TimeStampedModel, OrganizationScopedModel, SoftDeleteModel):
    """
    Master Supplier entity for Iron Scrap Dealer ERP.
    
    This model stores all information about suppliers who provide scrap materials.
    It integrates with Purchases, Inventory, Payments, and Ledger modules.
    
    Key Design Decisions:
    1. current_balance is denormalized (stored) for performance:
       - Calculating balance from millions of ledger transactions is slow
       - Real-time balance display is critical for purchase decisions
       - Consistency is guaranteed via atomic transactions in signals
       - Drift prevention: Balance is recalculated periodically via management command
    
    2. Address flattened into main model:
       - Most suppliers have single billing/shipping address
       - Reduces JOIN complexity for common queries
       - Can be extended later if multi-address becomes critical
    
    3. Materials as ManyToMany:
       - Suppliers often deal in multiple material types
       - Enables filtering: "Show me all Copper suppliers"
    """
    
    # === Basic Information ===
    supplier_code = models.CharField(
        max_length=20,
        unique=True,
        blank=True,
        help_text=_("Auto-generated unique identifier (e.g., SUP-0001)")
    )
    company_name = models.CharField(
        max_length=255,
        help_text=_("Legal entity name for tax invoices")
    )
    contact_person = models.CharField(
        max_length=100,
        blank=True,
        help_text=_("Primary contact person name")
    )
    mobile_primary = models.CharField(
        max_length=20,
        help_text=_("Primary mobile number for communication")
    )
    mobile_whatsapp = models.CharField(
        max_length=20,
        blank=True,
        help_text=_("WhatsApp number for digital weighbridge slips")
    )
    email = models.EmailField(
        blank=True,
        help_text=_("Email for official POs and tax documents")
    )
    
    # === Tax & Compliance ===
    ntn_number = models.CharField(
        max_length=50,
        blank=True,
        help_text=_("National Tax Number for withholding tax calculations")
    )
    cnic = models.CharField(
        max_length=20,
        blank=True,
        help_text=_("CNIC for individual suppliers (non-corporate)")
    )
    business_type = models.CharField(
        max_length=50,
        choices=[
            ('corporate', 'Corporate'),
            ('individual', 'Individual'),
            ('partnership', 'Partnership'),
            ('sole_proprietor', 'Sole Proprietor'),
        ],
        default='individual',
        help_text=_("Business type affects tax treatment")
    )
    category = models.ForeignKey(
        'suppliers.SupplierCategory',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='suppliers',
        help_text=_("Supplier classification (e.g., Factory Direct, Local Collector)")
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ('active', 'Active'),
            ('inactive', 'Inactive'),
            ('blocked', 'Blocked'),
        ],
        default='active',
        help_text=_("Blocked suppliers cannot create new purchase orders")
    )
    is_walk_in = models.BooleanField(
        default=False,
        help_text=_(
            "True for a one-off/walk-in supplier created inline from a "
            "Purchase (someone who shows up once or twice to sell goods, "
            "not an ongoing supplier relationship). Still a real Supplier "
            "row underneath — apps.purchases depends on a Supplier record "
            "for payable/balance tracking, receipts, and returns — but "
            "SupplierViewSet's list action excludes these from the main "
            "Suppliers directory so they don't clutter it. Retrieving one "
            "by ID (e.g. from a Purchase's detail page) still works "
            "normally; only the list view filters them out."
        ),
    )
    
    # === Blocking Information ===
    blocked_reason = models.TextField(
        blank=True,
        help_text=_("Reason for blocking this supplier")
    )
    blocked_by = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='blocked_suppliers',
        help_text=_("User who blocked this supplier")
    )
    blocked_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text=_("Timestamp when supplier was blocked")
    )
    
    # === Rating & Performance ===
    rating = models.DecimalField(
        max_digits=3,
        decimal_places=1,
        default=0.0,
        help_text=_("Supplier rating 1-5 based on quality and reliability")
    )
    preferred_material_grade = models.CharField(
        max_length=100,
        blank=True,
        help_text=_("Preferred material grade (e.g., HMS1, HMS2, Copper A)")
    )
    
    # === Financial Information ===
    credit_limit = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0.00,
        help_text=_("Maximum outstanding balance allowed")
    )
    opening_balance = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0.00,
        help_text=_("Balance brought forward from legacy systems")
    )
    current_balance = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0.00,
        help_text=_("Current outstanding balance (denormalized for performance)")
    )
    payment_terms_days = models.PositiveIntegerField(
        default=0,
        help_text=_("Payment terms in days (0 = immediate, 30 = Net-30)")
    )
    preferred_payment_method = models.CharField(
        max_length=50,
        choices=[
            ('cash', 'Cash'),
            ('bank_transfer', 'Bank Transfer'),
            ('check', 'Check'),
            ('online', 'Online Payment'),
        ],
        default='bank_transfer',
        help_text=_("Preferred payment method")
    )
    bank_name = models.CharField(
        max_length=100,
        blank=True,
        help_text=_("Bank name for transfers")
    )
    bank_account_no = models.CharField(
        max_length=50,
        blank=True,
        help_text=_("Bank account number")
    )
    iban = models.CharField(
        max_length=50,
        blank=True,
        help_text=_("IBAN for international transfers")
    )
    preferred_currency = models.CharField(
        max_length=3,
        default='PKR',
        help_text=_("Preferred currency for transactions")
    )
    is_tax_deductible = models.BooleanField(
        default=True,
        help_text=_("If true, auto-calculate withholding tax on payments")
    )
    tax_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00,
        help_text=_("Default tax percentage if not standard")
    )
    
    # === Iron Scrap Specific Fields ===
    materials = models.ManyToManyField(
        'suppliers.MaterialCategory',
        through='suppliers.SupplierMaterial',
        related_name='suppliers',
        help_text=_("Materials this supplier typically provides")
    )
    transport_charge_policy = models.CharField(
        max_length=20,
        choices=[
            ('supplier_pays', 'Supplier Pays'),
            ('buyer_pays', 'Buyer Pays'),
            ('shared', 'Shared'),
        ],
        default='supplier_pays',
        help_text=_("Who bears transportation costs")
    )
    default_transporter = models.CharField(
        max_length=255,
        blank=True,
        help_text=_("Default transporter name")
    )
    vehicle_number = models.CharField(
        max_length=20,
        blank=True,
        help_text=_("Supplier's default vehicle number")
    )
    weighbridge_preference = models.CharField(
        max_length=30,
        choices=[
            ('supplier_slip', 'Supplier Slip'),
            ('our_weighbridge', 'Our Weighbridge'),
            ('third_party', 'Third Party'),
        ],
        default='our_weighbridge',
        help_text=_("Preferred weighing method")
    )
    avg_moisture_deduction = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0.00,
        help_text=_("Default moisture/wastage deduction percentage")
    )
    quality_notes = models.TextField(
        blank=True,
        help_text=_("Internal notes on typical quality")
    )
    contract_type = models.CharField(
        max_length=30,
        choices=[
            ('spot_buy', 'Spot Buy'),
            ('monthly_contract', 'Monthly Contract'),
            ('yearly_agreement', 'Yearly Agreement'),
        ],
        default='spot_buy',
        help_text=_("Type of contractual relationship")
    )
    license_number = models.CharField(
        max_length=50,
        blank=True,
        help_text=_("Scrap dealing or environmental license number")
    )
    
    # === Address (Flattened) ===
    country = models.CharField(
        max_length=100,
        default='Pakistan',
        help_text=_("Country")
    )
    province = models.CharField(
        max_length=100,
        blank=True,
        help_text=_("Province/State")
    )
    city = models.CharField(
        max_length=100,
        blank=True,
        help_text=_("City")
    )
    postal_code = models.CharField(
        max_length=20,
        blank=True,
        help_text=_("Postal code")
    )
    full_address = models.TextField(
        blank=True,
        help_text=_("Complete street address")
    )
    pickup_location = models.CharField(
        max_length=255,
        blank=True,
        help_text=_("Location where we collect scrap from supplier")
    )
    
    # === Internal Notes ===
    internal_notes = models.TextField(
        blank=True,
        help_text=_("Internal notes visible only to staff")
    )
    remarks = models.TextField(
        blank=True,
        help_text=_("General remarks")
    )
    
    # === Audit Fields ===
    created_by = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_suppliers',
        help_text=_("User who created this supplier")
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = _("Supplier")
        verbose_name_plural = _("Suppliers")
        constraints = [
            models.UniqueConstraint(
                fields=['organization', 'supplier_code'],
                name='uniq_supplier_code_per_org'
            ),
            models.UniqueConstraint(
                fields=['organization', 'mobile_primary'],
                name='uniq_supplier_mobile_per_org_active',
                condition=models.Q(is_deleted=False, status='active')
            ) if hasattr(models, 'Q') else None,
        ]
        indexes = [
            models.Index(fields=['organization', 'status']),
            models.Index(fields=['organization', 'company_name']),
            models.Index(fields=['organization', 'mobile_primary']),
            models.Index(fields=['organization', 'ntn_number']),
            models.Index(fields=['status']),
            models.Index(fields=['rating']),
        ]

    def __str__(self):
        return f"{self.company_name} ({self.supplier_code})"

    def save(self, *args, **kwargs):
        if not self.supplier_code:
            # Lock held for the whole transaction (generation + insert) so
            # two concurrent creates can't compute the same code — see
            # _next_supplier_code's docstring and Customer.save() for the
            # identical pattern this mirrors.
            with transaction.atomic():
                self.supplier_code = _next_supplier_code(self.organization_id)
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)

    def block(self, user, reason):
        """Block this supplier with audit trail."""
        from django.utils import timezone
        self.status = 'blocked'
        self.blocked_reason = reason
        self.blocked_by = user
        self.blocked_at = timezone.now()
        self.save(update_fields=['status', 'blocked_reason', 'blocked_by', 'blocked_at', 'updated_at'])
    
    def unblock(self):
        """Unblock this supplier."""
        self.status = 'active'
        self.blocked_reason = ''
        self.blocked_by = None
        self.blocked_at = None
        self.save(update_fields=['status', 'blocked_reason', 'blocked_by', 'blocked_at', 'updated_at'])


class SupplierMaterial(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Through table for Supplier ↔ MaterialCategory relationship.
    
    Allows storing additional metadata about what materials a supplier provides,
    such as estimated volume and typical quality grade.
    """
    supplier = models.ForeignKey(
        'suppliers.Supplier',
        on_delete=models.CASCADE,
        related_name='supplier_materials'
    )
    material = models.ForeignKey(
        'suppliers.MaterialCategory',
        on_delete=models.CASCADE,
        related_name='supplier_materials'
    )
    is_primary = models.BooleanField(
        default=False,
        help_text=_("Is this the supplier's primary material?")
    )
    estimated_monthly_volume = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        help_text=_("Estimated monthly supply volume in kg")
    )
    quality_grade = models.CharField(
        max_length=20,
        choices=[
            ('A', 'Grade A'),
            ('B', 'Grade B'),
            ('C', 'Grade C'),
            ('mixed', 'Mixed'),
        ],
        default='mixed',
        help_text=_("Typical quality grade provided by this supplier")
    )

    class Meta:
        ordering = ['-is_primary', 'material__name']
        verbose_name = _("Supplier Material")
        verbose_name_plural = _("Supplier Materials")
        constraints = [
            models.UniqueConstraint(
                fields=['supplier', 'material'],
                name='uniq_supplier_material_pair'
            )
        ]
        indexes = [
            models.Index(fields=['supplier', 'is_primary']),
        ]

    def __str__(self):
        return f"{self.supplier.company_name} - {self.material.name}"


class SupplierDocument(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Attachments for supplier compliance documents.
    
    Supports contracts, tax certificates, CNIC copies, licenses, etc.
    Includes expiry tracking for proactive reminders.
    """
    document_type = models.CharField(
        max_length=50,
        choices=[
            ('contract', 'Contract'),
            ('tax_certificate', 'Tax Certificate'),
            ('cnic_copy', 'CNIC Copy'),
            ('business_license', 'Business License'),
            ('bank_documents', 'Bank Documents'),
            ('other', 'Other'),
        ],
        help_text=_("Type of document")
    )
    supplier = models.ForeignKey(
        'suppliers.Supplier',
        on_delete=models.CASCADE,
        related_name='documents'
    )
    file = models.FileField(
        upload_to='suppliers/documents/%Y/%m/',
        help_text=_("Uploaded document file")
    )
    expiry_date = models.DateField(
        null=True,
        blank=True,
        help_text=_("Document expiry date (for alerts)")
    )
    verified_by = models.ForeignKey(
        'accounts.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='verified_supplier_documents'
    )
    verified_at = models.DateTimeField(
        null=True,
        blank=True
    )
    notes = models.TextField(
        blank=True,
        help_text=_("Additional notes about this document")
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = _("Supplier Document")
        verbose_name_plural = _("Supplier Documents")
        indexes = [
            models.Index(fields=['supplier', 'document_type']),
            models.Index(fields=['expiry_date']),
            models.Index(fields=['organization', 'expiry_date']),
        ]

    def __str__(self):
        return f"{self.get_document_type_display()} - {self.supplier.company_name}"
    
    def verify(self, user):
        """Mark document as verified."""
        from django.utils import timezone
        self.verified_by = user
        self.verified_at = timezone.now()
        self.save(update_fields=['verified_by', 'verified_at', 'updated_at'])
