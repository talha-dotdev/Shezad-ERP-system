"""
Purchases module models (Stage 1).

Integration points with existing apps (per inspection — see the Stage 1
proposal accepted by the business owner):

  - Supplier            -> apps.suppliers.Supplier (NOT redefined here).
                           Supplier.current_balance / credit_limit /
                           status are the existing denormalized fields
                           this module updates/reads; no second balance
                           system is introduced.
  - Inventory Item       -> apps.inventory.Item (NOT redefined here).
  - Warehouse            -> apps.core.Warehouse (NOT redefined here).
  - Stock quantity changes -> apps.inventory.services.receive_stock() /
                           return_stock_to_supplier() ONLY. GoodsReceipt/PurchaseReturn
                           never touch apps.inventory.models.Stock
                           directly — that logic lives in Stage 2's
                           service layer, mirroring
                           apps.inventory.services exactly (atomic,
                           select_for_update, one StockMovement per
                           change).
  - Audit trail          -> apps.core.models.AuditLog (NOT a new table).
  - Permissions          -> apps.accounts.Permission/Role, seeded via
                           migration 0002_seed_permissions.py, exactly
                           like apps.customers does.

Stage 1 scope: models, relationships, admin, migrations only. No
serializers/views/URLs/frontend, and no business-logic methods that
mutate Stock or Supplier.current_balance — those are Stage 2 (the
service layer) so that a model file never silently does something as
consequential as a stock or balance change as a side effect of .save().
"""

from decimal import Decimal

from django.conf import settings
from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models, transaction
from django.db.models import IntegerField
from django.db.models.functions import Cast, Substr
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from apps.core.models import OrganizationScopedModel, TimeStampedModel, UUIDModel
from apps.core.settings_registry import get_setting_value
from apps.inventory.models import Item as InventoryItem

# ---------------------------------------------------------------------------
# Numbering helpers
#
# Mirrors apps.suppliers.models._next_supplier_code / apps.customers.models.
# _next_customer_code / apps.inventory.models._next_item_code exactly (same
# select_for_update()-inside-atomic-transaction approach), extended with a
# year segment because the business owner's spec explicitly asks for
# PUR-2026-0001 / GR-2026-0001 / PRET-2026-0001 rather than a flat sequence.
# The sequence resets per calendar year per organization (prefix includes
# the year, so "PUR-2026-" and "PUR-2027-" are numbered independently).
# ---------------------------------------------------------------------------

# Settings module (Phase 3): these are now only the *fallback* prefixes,
# used when an org has no override in apps.core.settings_registry
# (keys purchases.numbering_prefix / purchases.receipt_numbering_prefix /
# purchases.return_numbering_prefix). save() below resolves the effective
# prefix per-organization at generation time; existing document numbers
# are never touched.
PURCHASE_NUMBER_PREFIX = "PUR"
GOODS_RECEIPT_NUMBER_PREFIX = "GR"
PURCHASE_RETURN_NUMBER_PREFIX = "PRET"


def _next_numbered_code(model, field_name, organization_id, prefix):
    """
    Shared implementation for the three numbering schemes below. Returns
    e.g. "PUR-2026-0001". `model`/`field_name` are passed in rather than
    hardcoded so the same select_for_update()-locked query works for
    PurchaseOrder.purchase_number, GoodsReceipt.receipt_number, and
    PurchaseReturn.return_number without three near-identical copies.
    """
    year = timezone.now().year
    full_prefix = f"{prefix}-{year}-"
    filter_kwargs = {
        "organization_id": organization_id,
        f"{field_name}__startswith": full_prefix,
    }
    last_number = (
        model.objects.select_for_update()
        .filter(**filter_kwargs)
        .annotate(
            code_number=Cast(Substr(field_name, len(full_prefix) + 1), IntegerField())
        )
        .order_by("-code_number")
        .values_list("code_number", flat=True)
        .first()
    )
    next_number = (last_number or 0) + 1
    return f"{full_prefix}{next_number:04d}"


PAYMENT_METHOD_CHOICES = [
    ("cash", "Cash"),
    ("bank_transfer", "Bank Transfer"),
    ("check", "Check"),
    ("online", "Online Payment"),
]
"""Mirrors apps.suppliers.Supplier.preferred_payment_method choices
exactly, so a purchase's payment method vocabulary matches the
supplier's — not a second, drifting list of payment methods."""


class PurchaseOrder(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Header record for Supplier -> Purchase Order -> Receiving -> Inventory
    Stock Movement -> Supplier Payable.

    IMPORTANT: creating/saving a PurchaseOrder never touches
    apps.inventory.models.Stock or apps.suppliers.Supplier.current_balance.
    Those effects only happen via GoodsReceipt (stock increase),
    PurchaseReturn (stock decrease), and PurchasePayment/PurchaseReturn
    (balance adjustment) — all through Stage 2's service layer, which is
    the only code path allowed to call apps.inventory.services and update
    Supplier.current_balance. This model intentionally has no method that
    does either, so a plain .save() here can never have a side effect on
    stock or payable — matching the module plan's requirement that
    ordering goods must not, by itself, move inventory.
    """

    DRAFT = "DRAFT"
    ORDERED = "ORDERED"
    PARTIALLY_RECEIVED = "PARTIALLY_RECEIVED"
    RECEIVED = "RECEIVED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    STATUS_CHOICES = [
        (DRAFT, "Draft"),
        (ORDERED, "Ordered"),
        (PARTIALLY_RECEIVED, "Partially Received"),
        (RECEIVED, "Received"),
        (COMPLETED, "Completed"),
        (CANCELLED, "Cancelled"),
    ]
    # Stage 2 will enforce this as the only allowed set of forward
    # transitions (plus CANCELLED from any non-terminal state). Recorded
    # here, not implemented here, so both the model docstring and the
    # future service layer agree on one source of truth.
    ALLOWED_STATUS_TRANSITIONS = {
        DRAFT: {ORDERED, CANCELLED},
        ORDERED: {PARTIALLY_RECEIVED, RECEIVED, CANCELLED},
        PARTIALLY_RECEIVED: {RECEIVED, CANCELLED},
        RECEIVED: {COMPLETED, CANCELLED},
        COMPLETED: set(),
        CANCELLED: set(),
    }

    UNPAID = "UNPAID"
    PARTIALLY_PAID = "PARTIALLY_PAID"
    PAID = "PAID"
    OVERDUE = "OVERDUE"
    PAYMENT_STATUS_CHOICES = [
        (UNPAID, "Unpaid"),
        (PARTIALLY_PAID, "Partially Paid"),
        (PAID, "Paid"),
        (OVERDUE, "Overdue"),
    ]

    purchase_number = models.CharField(
        max_length=30,
        blank=True,
        help_text=_("Auto-generated, e.g. PUR-2026-0001"),
    )
    supplier = models.ForeignKey(
        "suppliers.Supplier",
        on_delete=models.PROTECT,
        related_name="purchase_orders",
        help_text=_("Existing Supplier record — not duplicated here"),
    )
    warehouse = models.ForeignKey(
        "core.Warehouse",
        on_delete=models.PROTECT,
        related_name="purchase_orders",
        help_text=_("Warehouse/location goods will be received into"),
    )
    order_date = models.DateField(default=timezone.now)
    expected_delivery_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=DRAFT)

    payment_status = models.CharField(
        max_length=20, choices=PAYMENT_STATUS_CHOICES, default=UNPAID
    )
    payment_method = models.CharField(
        max_length=20, choices=PAYMENT_METHOD_CHOICES, blank=True,
        help_text=_("Primary/expected payment method for this purchase"),
    )
    payment_terms_days = models.PositiveIntegerField(
        default=0,
        help_text=_("Copied from Supplier.payment_terms_days at creation time; 0 = due on receipt"),
    )
    due_date = models.DateField(null=True, blank=True)

    # --- Financial totals (Decimal only; computed by Stage 2 serializers
    # from PurchaseItem rows + these header-level charges, never floats) ---
    subtotal = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(0)])
    discount_amount = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(0)])
    tax_amount = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(0)])
    transport_charges = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(0)])
    other_charges = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(0)])
    grand_total = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(0)])
    amount_paid = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(0)],
        help_text=_("Denormalized sum of this purchase's PurchasePayment rows"),
    )

    notes = models.TextField(blank=True)
    internal_remarks = models.TextField(blank=True, help_text=_("Internal-only remarks, not shown on printed invoice"))

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_purchase_orders",
    )
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cancelled_purchase_orders",
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancel_reason = models.TextField(blank=True)

    class Meta:
        db_table = "purchase_orders"
        ordering = ["-created_at"]
        verbose_name = _("Purchase Order")
        verbose_name_plural = _("Purchase Orders")
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "purchase_number"], name="uniq_purchase_number_per_org"
            ),
        ]
        indexes = [
            models.Index(fields=["organization", "status"]),
            models.Index(fields=["organization", "payment_status"]),
            models.Index(fields=["organization", "supplier"]),
            models.Index(fields=["organization", "purchase_number"]),
            models.Index(fields=["organization", "order_date"]),
        ]

    def __str__(self):
        return f"{self.purchase_number} — {self.supplier.company_name}"

    @property
    def balance_amount(self):
        """
        grand_total - amount_paid, computed rather than stored — same
        reasoning as apps.inventory.models.Stock.available_quantity: a
        derived number is never allowed to drift out of sync with the
        two stored numbers it comes from.
        """
        return self.grand_total - self.amount_paid

    def save(self, *args, **kwargs):
        if not self.purchase_number:
            with transaction.atomic():
                self.purchase_number = _next_numbered_code(
                    PurchaseOrder,
                    "purchase_number",
                    self.organization_id,
                    get_setting_value(self.organization_id, "purchases.numbering_prefix", default=PURCHASE_NUMBER_PREFIX),
                )
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)


class PurchaseItem(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    One purchased line within a PurchaseOrder. Uses the EXISTING
    apps.inventory.Item — no second material/item model.

    `received_quantity` / `returned_quantity` are running totals
    maintained by Stage 2's service layer as GoodsReceiptItem /
    PurchaseReturnItem rows are processed. `quantity` itself (the
    originally ordered amount) is NEVER modified after creation, per the
    module plan's auditability rule — a correction is a new
    GoodsReceipt/PurchaseReturn, never an edit to this row's `quantity`.
    """

    purchase = models.ForeignKey(
        "purchases.PurchaseOrder", on_delete=models.CASCADE, related_name="items"
    )
    item = models.ForeignKey(
        InventoryItem, on_delete=models.PROTECT, related_name="purchase_items"
    )
    quantity = models.DecimalField(
        max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))],
        help_text=_("Originally ordered quantity — never edited after creation"),
    )
    unit = models.CharField(
        max_length=20,
        choices=InventoryItem.UNIT_CHOICES,
        help_text=_("Copied from Item.unit at creation time; kept even if Item.unit later changes"),
    )
    rate = models.DecimalField(
        max_digits=14, decimal_places=2, validators=[MinValueValidator(0)],
        help_text=_("Unit purchase price"),
    )
    discount_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(0)])
    tax_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(0)])
    line_total = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(0)],
        help_text=_("(quantity * rate) - discount_amount + tax_amount — calculated server-side in Stage 2"),
    )
    allocated_charges = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(0)],
        help_text=_(
            "This line's share of purchase.transport_charges + purchase.other_charges "
            "(landed-cost allocation) — computed server-side by "
            "apps.purchases.services.recalculate_purchase_totals, proportional to this "
            "line's base value (quantity * rate) relative to the purchase's total base "
            "value. See landed_unit_cost below for the resulting per-unit cost."
        ),
    )
    landed_unit_cost = models.DecimalField(
        max_digits=16,
        decimal_places=6,
        default=Decimal("0.00"),
        validators=[MinValueValidator(0)],
        help_text=_(
            "(quantity * rate + allocated_charges) / quantity — the TRUE per-unit cost "
            "once transport/other purchase charges are allocated in. This is what "
            "apps.purchases.services.create_goods_receipt passes to "
            "apps.inventory.services.receive_stock() as unit_cost — NOT `rate` — so "
            "Stock.average_cost reflects the full landed cost, not just the negotiated "
            "purchase price."
        ),
    )

    received_quantity = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(0)],
        help_text=_("Denormalized running total from GoodsReceiptItem rows"),
    )
    returned_quantity = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(0)],
        help_text=_("Denormalized running total from PurchaseReturnItem rows"),
    )

    notes = models.TextField(blank=True)

    class Meta:
        db_table = "purchase_items"
        ordering = ["created_at"]
        verbose_name = _("Purchase Item")
        verbose_name_plural = _("Purchase Items")
        indexes = [
            models.Index(fields=["organization", "purchase"]),
            models.Index(fields=["organization", "item"]),
        ]

    def __str__(self):
        return f"{self.item.name} x {self.quantity} ({self.purchase.purchase_number})"

    @property
    def pending_quantity(self):
        """Ordered but not yet received — never negative in correct data."""
        return self.quantity - self.received_quantity

    @property
    def returnable_quantity(self):
        """Received but not yet returned — the ceiling Stage 2 must enforce
        when validating a new PurchaseReturnItem."""
        return self.received_quantity - self.returned_quantity


class GoodsReceipt(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Receiving/Goods Receipt event against a PurchaseOrder. Supports
    partial receiving (multiple GoodsReceipt rows per PurchaseOrder).

    Stage 2's service layer is the only code path that may create a
    GoodsReceiptItem and call apps.inventory.services.receive_stock() for
    it — both must happen in the same atomic transaction as this header,
    exactly like apps.inventory.services.transfer_stock() /
    complete_transfer() already do for StockTransfer, so a GoodsReceipt
    can never exist without its stock movement or vice versa.

    Only COMPLETED is a real terminal state that has already affected
    stock; CANCELLED exists for a receipt that failed
    validation/approval before any stock changed. A completed receipt is
    never edited — a mistake is corrected with a new, opposite
    transaction (a PurchaseReturn), the same ledger philosophy already
    used by apps.inventory.models.StockMovement.
    """

    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    STATUS_CHOICES = [
        (COMPLETED, "Completed"),
        (CANCELLED, "Cancelled"),
    ]

    receipt_number = models.CharField(max_length=30, blank=True, help_text=_("Auto-generated, e.g. GR-2026-0001"))
    purchase = models.ForeignKey(
        "purchases.PurchaseOrder", on_delete=models.PROTECT, related_name="goods_receipts"
    )
    supplier = models.ForeignKey(
        "suppliers.Supplier", on_delete=models.PROTECT, related_name="goods_receipts",
        help_text=_("Denormalized from purchase.supplier at creation time for query convenience"),
    )
    receipt_date = models.DateField(default=timezone.now)
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="goods_receipts_received",
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=COMPLETED)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "goods_receipts"
        ordering = ["-created_at"]
        verbose_name = _("Goods Receipt")
        verbose_name_plural = _("Goods Receipts")
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "receipt_number"], name="uniq_receipt_number_per_org"
            ),
        ]
        indexes = [
            models.Index(fields=["organization", "purchase"]),
            models.Index(fields=["organization", "receipt_date"]),
        ]

    def __str__(self):
        return f"{self.receipt_number} for {self.purchase.purchase_number}"

    def save(self, *args, **kwargs):
        if not self.receipt_number:
            with transaction.atomic():
                self.receipt_number = _next_numbered_code(
                    GoodsReceipt,
                    "receipt_number",
                    self.organization_id,
                    get_setting_value(self.organization_id, "purchases.receipt_numbering_prefix", default=GOODS_RECEIPT_NUMBER_PREFIX),
                )
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)


class GoodsReceiptItem(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    One line of a GoodsReceipt — the received quantity for one
    PurchaseItem on this receipt. `stock_movement` links back to the
    exact apps.inventory.models.StockMovement row that
    apps.inventory.services.receive_stock() created for this line,
    satisfying the module plan's "every inventory-affecting action must
    be traceable" requirement without duplicating any inventory fields
    here.
    """

    goods_receipt = models.ForeignKey(
        "purchases.GoodsReceipt", on_delete=models.CASCADE, related_name="items"
    )
    purchase_item = models.ForeignKey(
        "purchases.PurchaseItem", on_delete=models.PROTECT, related_name="goods_receipt_items"
    )
    received_quantity = models.DecimalField(
        max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )
    stock_movement = models.ForeignKey(
        "inventory.StockMovement",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        help_text=_("The RECEIPT StockMovement this line produced via inventory.services.receive_stock()"),
    )
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "goods_receipt_items"
        ordering = ["created_at"]
        verbose_name = _("Goods Receipt Item")
        verbose_name_plural = _("Goods Receipt Items")
        indexes = [
            models.Index(fields=["organization", "goods_receipt"]),
            models.Index(fields=["organization", "purchase_item"]),
        ]

    def __str__(self):
        return f"{self.received_quantity} of {self.purchase_item.item.name}"


class PurchaseReturn(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Return-to-supplier against an existing PurchaseOrder. NEVER modifies
    PurchaseOrder/PurchaseItem.quantity — only PurchaseItem.returned_quantity
    (a separate running total) changes, keeping the original purchase
    record historically intact per the module plan's auditability rule.

    Only a PROCESSED return has actually decreased stock / adjusted the
    supplier's payable; REQUESTED and APPROVED are pre-effect states.
    Stage 2's service layer is the only code path allowed to move a
    return to PROCESSED, and doing so must, in one atomic transaction,
    call apps.inventory.services.return_stock_to_supplier() for every line AND
    adjust apps.suppliers.Supplier.current_balance — mirroring how
    apps.inventory.services.complete_transfer() bundles its stock effect
    with its own status change.
    """

    REQUESTED = "REQUESTED"
    APPROVED = "APPROVED"
    PROCESSED = "PROCESSED"
    CANCELLED = "CANCELLED"
    STATUS_CHOICES = [
        (REQUESTED, "Requested"),
        (APPROVED, "Approved"),
        (PROCESSED, "Processed"),
        (CANCELLED, "Cancelled"),
    ]

    return_number = models.CharField(max_length=30, blank=True, help_text=_("Auto-generated, e.g. PRET-2026-0001"))
    purchase = models.ForeignKey(
        "purchases.PurchaseOrder", on_delete=models.PROTECT, related_name="returns"
    )
    supplier = models.ForeignKey(
        "suppliers.Supplier", on_delete=models.PROTECT, related_name="purchase_returns",
        help_text=_("Denormalized from purchase.supplier at creation time for query convenience"),
    )
    return_date = models.DateField(default=timezone.now)
    reason = models.TextField(help_text=_("Why goods are being returned, e.g. quality issue"))
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=REQUESTED)
    deduction_amount = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(0)],
        help_text=_("Amount the supplier deducts/keeps — e.g. a restocking or handling fee. Reduces the refund."),
    )
    transport_charges = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(0)],
        help_text=_("Cost of transporting the returned goods back to the supplier. Reduces the refund."),
    )
    total_return_amount = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(0)],
        help_text=_(
            "NET refund/credit — sum of this return's PurchaseReturnItem.return_amount, "
            "minus deduction_amount and transport_charges. This is the amount "
            "process_purchase_return() actually credits against the supplier's balance: "
            "deductions are money the supplier keeps, so they were never really owed back."
        ),
    )
    notes = models.TextField(blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="created_purchase_returns",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="approved_purchase_returns",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="processed_purchase_returns",
    )
    processed_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="cancelled_purchase_returns",
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "purchase_returns"
        ordering = ["-created_at"]
        verbose_name = _("Purchase Return")
        verbose_name_plural = _("Purchase Returns")
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "return_number"], name="uniq_purchase_return_number_per_org"
            ),
        ]
        indexes = [
            models.Index(fields=["organization", "purchase"]),
            models.Index(fields=["organization", "status"]),
        ]

    def __str__(self):
        return f"{self.return_number} against {self.purchase.purchase_number}"

    @property
    def gross_return_value(self):
        """total_return_amount + what was deducted — i.e. what the
        returned goods were worth before the supplier's cut and
        transport came out. Computed, not stored, same reasoning as
        PurchaseOrder.balance_amount."""
        return self.total_return_amount + self.deduction_amount + self.transport_charges

    def save(self, *args, **kwargs):
        if not self.return_number:
            with transaction.atomic():
                self.return_number = _next_numbered_code(
                    PurchaseReturn,
                    "return_number",
                    self.organization_id,
                    get_setting_value(self.organization_id, "purchases.return_numbering_prefix", default=PURCHASE_RETURN_NUMBER_PREFIX),
                )
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)


class PurchaseReturnItem(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    One returned line. `condition` records the physical state of the
    returned goods (separate from `reason`, which is header-level in
    PurchaseReturn — a return can cover multiple items with one overall
    reason but each item may be in different condition).

    `stock_movement` links to the RETURN StockMovement produced by
    apps.inventory.services.return_stock_to_supplier() for this line — same
    traceability pattern as GoodsReceiptItem.stock_movement above.
    """

    GOOD = "GOOD"
    DAMAGED = "DAMAGED"
    DEFECTIVE = "DEFECTIVE"
    WRONG_ITEM = "WRONG_ITEM"
    CONDITION_CHOICES = [
        (GOOD, "Good"),
        (DAMAGED, "Damaged"),
        (DEFECTIVE, "Defective"),
        (WRONG_ITEM, "Wrong Item"),
    ]

    purchase_return = models.ForeignKey(
        "purchases.PurchaseReturn", on_delete=models.CASCADE, related_name="items"
    )
    purchase_item = models.ForeignKey(
        "purchases.PurchaseItem", on_delete=models.PROTECT, related_name="return_items"
    )
    returned_quantity = models.DecimalField(
        max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )
    rate = models.DecimalField(
        max_digits=14, decimal_places=2, validators=[MinValueValidator(0)],
        help_text=_("Copied from the original PurchaseItem.rate at creation time"),
    )
    return_amount = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0.00"), validators=[MinValueValidator(0)],
        help_text=_("returned_quantity * rate (+/- tax adjustment) — calculated server-side in Stage 2"),
    )
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES, default=GOOD)
    stock_movement = models.ForeignKey(
        "inventory.StockMovement",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        help_text=_("The RETURN StockMovement this line produced via inventory.services.return_stock_to_supplier()"),
    )
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "purchase_return_items"
        ordering = ["created_at"]
        verbose_name = _("Purchase Return Item")
        verbose_name_plural = _("Purchase Return Items")
        indexes = [
            models.Index(fields=["organization", "purchase_return"]),
            models.Index(fields=["organization", "purchase_item"]),
        ]

    def __str__(self):
        return f"{self.returned_quantity} of {self.purchase_item.item.name}"


class PurchasePayment(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Payment recorded against a PurchaseOrder.

    Transitional integration point (per business owner's confirmation):
    no Khata/financial module exists yet, so this is where a purchase
    payment is stored FOR NOW. Deliberately kept minimal and
    self-contained — a purchase FK, amount, method, date, recorded_by —
    so that when a Khata/ledger module is built, that module can either
    (a) read these rows as its source data, or (b) migrate them into its
    own ledger table, without requiring any change to PurchaseOrder,
    PurchaseItem, GoodsReceipt, or PurchaseReturn. Nothing about the rest
    of this app depends on PurchasePayment's internal structure beyond
    PurchaseOrder.amount_paid, which Stage 2's service layer keeps in
    sync with the sum of these rows.
    """

    purchase = models.ForeignKey(
        "purchases.PurchaseOrder", on_delete=models.PROTECT, related_name="payments"
    )
    amount = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES)
    payment_date = models.DateField(default=timezone.now)
    reference = models.CharField(max_length=100, blank=True, help_text=_("Cheque no. / transaction ref, etc."))
    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="recorded_purchase_payments",
    )

    class Meta:
        db_table = "purchase_payments"
        ordering = ["-payment_date", "-created_at"]
        verbose_name = _("Purchase Payment")
        verbose_name_plural = _("Purchase Payments")
        indexes = [
            models.Index(fields=["organization", "purchase"]),
            models.Index(fields=["organization", "payment_date"]),
        ]

    def __str__(self):
        return f"{self.amount} paid on {self.purchase.purchase_number}"


def _supplier_bill_upload_path(instance, filename):
    return f"purchases/supplier_bills/{instance.organization_id}/{instance.purchase_id}/{filename}"


class SupplierBill(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    The ORIGINAL bill/invoice document received from the supplier —
    distinct from any ERP-generated printable purchase invoice (which is
    rendered on demand from PurchaseOrder/PurchaseItem data in Stage 2+
    and is not stored as a file/model at all, so the two are never
    confused at the schema level either).

    A purchase can have more than one SupplierBill row over time
    ("Replace" keeps history instead of overwriting — per the module
    plan's "do not silently overwrite" rule); exactly one row per
    purchase should have `is_active=True` at any time, enforced by
    Stage 2's upload/replace logic. Uses Django's normal FileField
    against the project's existing MEDIA_ROOT/MEDIA_URL config —
    no separate storage mechanism introduced.
    """

    purchase = models.ForeignKey(
        "purchases.PurchaseOrder", on_delete=models.CASCADE, related_name="supplier_bills"
    )
    file = models.FileField(
        upload_to=_supplier_bill_upload_path,
        validators=[FileExtensionValidator(allowed_extensions=["pdf", "jpg", "jpeg", "png"])],
        help_text=_("Original supplier bill/invoice — PDF, JPG, JPEG, or PNG"),
    )
    original_filename = models.CharField(max_length=255, blank=True)
    is_active = models.BooleanField(
        default=True,
        help_text=_("Exactly one active bill per purchase is the one shown/downloaded by default"),
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="uploaded_supplier_bills",
    )
    replaced_by = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="replaces",
        help_text=_("Set on the old row when a newer SupplierBill supersedes it"),
    )
    deleted_at = models.DateTimeField(
        null=True, blank=True,
        help_text=_("Soft-delete timestamp — SupplierDocument-style, kept for audit rather than hard-deleted"),
    )
    deleted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
    )

    class Meta:
        db_table = "purchase_supplier_bills"
        ordering = ["-created_at"]
        verbose_name = _("Supplier Bill")
        verbose_name_plural = _("Supplier Bills")
        indexes = [
            models.Index(fields=["organization", "purchase"]),
            models.Index(fields=["organization", "is_active"]),
        ]

    def __str__(self):
        return f"Bill for {self.purchase.purchase_number}"
