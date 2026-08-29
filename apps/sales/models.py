"""
Sales module models (Sales Orders, Deliveries, Returns, Payments).

Deliberately reuses, rather than re-implements:
  - apps.customers.Customer for the customer relationship (credit limit,
    payment terms, balance) — no second Customer model.
  - apps.core.Warehouse for the delivery/issue location.
  - apps.inventory.Item for line items, and apps.inventory.services for
    every actual Stock.quantity change (issue on delivery, receive on a
    processed return) — this app never touches Stock or StockMovement
    directly; see apps/sales/services.py (Stage 3).
  - apps.core.models.OrganizationScopedModel / UUIDModel / TimeStampedModel
    for the same UUID PK + timestamps + organization-scoping foundation
    every other app uses.
  - apps.core.models.AuditLog for the audit trail (Stage 3 views.py) —
    no second audit table.

Ordered quantity is never overwritten. SalesItem.quantity_ordered is set
once at creation; delivered_quantity and returned_quantity are separate
running totals updated by SalesDelivery/SalesReturn processing (Stage 3),
so the original order is always auditable.
"""

from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.db.models import IntegerField
from django.db.models.functions import Cast, Substr
from django.utils import timezone

from apps.core.models import OrganizationScopedModel, TimeStampedModel, UUIDModel
from apps.core.settings_registry import get_setting_value
from apps.inventory.models import Item

# ---------------------------------------------------------------------------
# Sequential numbering helpers
#
# Same pattern as apps.customers._next_customer_code / apps.inventory's
# item_code generation: select_for_update() inside the same transaction
# that saves the new row (see each model's save() below), ordered by the
# cast numeric suffix so more than 4 digits never sorts incorrectly.
#
# Year-scoped (SAL-2026-0001, SR-2026-0001, DEL-2026-0001) per the module
# spec — the sequence resets each calendar year, scoped per-organization.
# ---------------------------------------------------------------------------


def _next_year_scoped_number(*, model, field_name, prefix, organization_id):
    last_number = (
        model.objects.select_for_update()
        .filter(organization_id=organization_id, **{f"{field_name}__startswith": prefix})
        .annotate(
            code_number=Cast(
                Substr(field_name, len(prefix) + 1), IntegerField()
            )
        )
        .order_by("-code_number")
        .values_list("code_number", flat=True)
        .first()
    )
    next_number = (last_number or 0) + 1
    return f"{prefix}{next_number:04d}"


def _next_sale_number(organization_id):
    # Settings module: prefix is configurable per-org (Settings ->
    # Sales -> "Sales Order Number Prefix", key "sales.numbering_prefix",
    # default "SAL"); the "-<year>-0001" scheme itself is unchanged.
    # Changing the prefix only affects numbers generated from then on —
    # _next_year_scoped_number() only ever looks at rows whose number
    # starts with the *current* prefix, so existing "SAL-2026-0001" rows
    # are never touched even after the prefix changes.
    base = get_setting_value(organization_id, "sales.numbering_prefix")
    prefix = f"{base}-{timezone.now().year}-"
    return _next_year_scoped_number(
        model=SalesOrder, field_name="sale_number", prefix=prefix, organization_id=organization_id
    )


def _next_delivery_number(organization_id):
    base = get_setting_value(organization_id, "sales.delivery_numbering_prefix")
    prefix = f"{base}-{timezone.now().year}-"
    return _next_year_scoped_number(
        model=SalesDelivery, field_name="delivery_number", prefix=prefix, organization_id=organization_id
    )


def _next_return_number(organization_id):
    base = get_setting_value(organization_id, "sales.return_numbering_prefix")
    prefix = f"{base}-{timezone.now().year}-"
    return _next_year_scoped_number(
        model=SalesReturn, field_name="return_number", prefix=prefix, organization_id=organization_id
    )


def _money_field(**overrides):
    kwargs = {"max_digits": 14, "decimal_places": 2, "default": Decimal("0"), "validators": [MinValueValidator(0)]}
    kwargs.update(overrides)
    return models.DecimalField(**kwargs)


def _qty_field(**overrides):
    kwargs = {"max_digits": 14, "decimal_places": 3, "default": Decimal("0"), "validators": [MinValueValidator(0)]}
    kwargs.update(overrides)
    return models.DecimalField(**kwargs)


class SalesOrder(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    A single sale to a Customer (module spec, Section 2).

    Workflow: DRAFT -> CONFIRMED -> PARTIALLY_DELIVERED -> DELIVERED ->
    COMPLETED, with CANCELLED reachable from any non-terminal state.
    Valid-transition enforcement lives in apps/sales/services.py (Stage 3)
    rather than here, matching how apps.inventory.StockTransfer's
    submit/complete/cancel transitions are enforced in services.py, not
    on the model itself.

    payment_status is intentionally a stored, denormalized field (not a
    property) recalculated inside the same atomic transaction as any
    change to grand_total/amount_paid (Stage 3 services.py) — the same
    denormalize-for-read-performance choice apps.suppliers.Supplier makes
    for current_balance, with the same "recalculate under a lock, inside
    one transaction" discipline apps.inventory.services uses for Stock.
    """

    DRAFT = "draft"
    CONFIRMED = "confirmed"
    PARTIALLY_DELIVERED = "partially_delivered"
    DELIVERED = "delivered"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    STATUS_CHOICES = [
        (DRAFT, "Draft"),
        (CONFIRMED, "Confirmed"),
        (PARTIALLY_DELIVERED, "Partially Delivered"),
        (DELIVERED, "Delivered"),
        (COMPLETED, "Completed"),
        (CANCELLED, "Cancelled"),
    ]

    UNPAID = "unpaid"
    PARTIALLY_PAID = "partially_paid"
    PAID = "paid"
    OVERDUE = "overdue"
    RETURNED = "returned"
    PAYMENT_STATUS_CHOICES = [
        (UNPAID, "Unpaid"),
        (PARTIALLY_PAID, "Partially Paid"),
        (PAID, "Paid"),
        (OVERDUE, "Overdue"),
        (RETURNED, "Returned"),
    ]

    # Mirrors apps.customers.Customer.PAYMENT_TERMS_CHOICES (kept as a
    # separate choices list, not a shared import, since a sale's payment
    # terms are copied from the customer at creation time and may then be
    # edited independently for that one sale — same "copy, don't couple"
    # reasoning as SalesItem.unit copying Item.unit below).
    CASH = "cash"
    DUE_ON_RECEIPT = "due_on_receipt"
    NET_7 = "net_7"
    NET_15 = "net_15"
    NET_30 = "net_30"
    NET_60 = "net_60"
    PAYMENT_TERMS_CHOICES = [
        (CASH, "Cash"),
        (DUE_ON_RECEIPT, "Due on Receipt"),
        (NET_7, "7 Days"),
        (NET_15, "15 Days"),
        (NET_30, "30 Days"),
        (NET_60, "60 Days"),
    ]

    sale_number = models.CharField(
        max_length=20,
        editable=False,
        help_text="Auto-generated (e.g. SAL-2026-0001). Never set by the client.",
    )
    customer = models.ForeignKey(
        "customers.Customer",
        on_delete=models.PROTECT,
        related_name="sales",
        null=True,
        blank=True,
        help_text="Blank for a walk-in sale — see walk_in_customer_name/phone below.",
    )
    # Walk-in support: a person who buys on the spot without being a
    # registered Customer record. Deliberately NOT auto-creating a
    # throwaway Customer row for every walk-in (that would pollute the
    # real Customer list/credit-limit/balance system with one-off
    # names) — these two plain fields are the sale's own record of who
    # it was sold to when there's no Customer to point at. Exactly one
    # of {customer} or {walk_in_customer_name} must be set — enforced in
    # SalesOrderWriteSerializer.validate(), not here.
    walk_in_customer_name = models.CharField(max_length=150, blank=True)
    walk_in_customer_phone = models.CharField(max_length=30, blank=True)
    warehouse = models.ForeignKey(
        "core.Warehouse",
        on_delete=models.PROTECT,
        related_name="sales",
    )
    sale_date = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=DRAFT)
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default=UNPAID)
    payment_terms = models.CharField(max_length=20, choices=PAYMENT_TERMS_CHOICES, default=CASH)
    due_date = models.DateField(null=True, blank=True)

    subtotal = _money_field()
    discount = _money_field()
    tax = _money_field()
    transport_charges = _money_field()
    other_charges = _money_field()
    grand_total = _money_field()
    amount_paid = _money_field()
    amount_due = _money_field()

    notes = models.TextField(blank=True)
    internal_remarks = models.TextField(
        blank=True, help_text="Staff-only remarks; never shown on the printable invoice."
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="sales_created"
    )
    confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="sales_confirmed"
    )
    confirmed_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="sales_cancelled"
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancel_reason = models.TextField(blank=True)

    class Meta:
        db_table = "sales_orders"
        verbose_name = "Sales Order"
        verbose_name_plural = "Sales Orders"
        ordering = ["-sale_date", "-created_at"]
        indexes = [
            models.Index(fields=["organization", "status"]),
            models.Index(fields=["organization", "payment_status"]),
            models.Index(fields=["organization", "customer"]),
            models.Index(fields=["organization", "sale_date"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "sale_number"],
                name="uniq_sale_number_per_org",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.sale_number:
            with transaction.atomic():
                self.sale_number = _next_sale_number(self.organization_id)
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)

    @property
    def customer_display_name(self):
        if self.customer_id:
            return self.customer.name
        return self.walk_in_customer_name or "Walk-in Customer"

    @property
    def has_returns(self):
        # PROCESSED specifically, not "any non-cancelled return" — a
        # merely Requested or Approved return hasn't actually returned
        # anything yet (module spec Section 7: no stock effect until
        # Processed), so it shouldn't yet mark the sale as returned.
        return self.returns.filter(status=SalesReturn.PROCESSED).exists()

    def __str__(self):
        return f"{self.sale_number} — {self.customer_display_name}"


class SalesItem(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    One line of a SalesOrder (module spec, Section 3).

    quantity_ordered is set once at creation and never mutated afterwards
    — delivered_quantity and returned_quantity are separate running
    totals maintained by SalesDelivery/SalesReturn processing (Stage 3
    services.py), so the original order is always auditable regardless
    of how much has since shipped or come back.
    """

    sale = models.ForeignKey(SalesOrder, on_delete=models.CASCADE, related_name="items")
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="sales_items")
    # Copied from Item.unit at creation (not a live FK-through lookup) so
    # a line item's recorded unit stays fixed even if the Item's own
    # default unit is edited later — same reasoning as Item.selling_price
    # being copied into `rate` below rather than read live at invoice time.
    unit = models.CharField(max_length=20, choices=Item.UNIT_CHOICES, default=Item.UNIT_PCS)

    quantity_ordered = _qty_field(validators=[MinValueValidator(Decimal("0.001"))])
    rate = _money_field()
    discount = _money_field()
    tax = _money_field()
    line_total = _money_field()

    delivered_quantity = _qty_field()
    returned_quantity = _qty_field()

    class Meta:
        db_table = "sales_items"
        verbose_name = "Sales Item"
        verbose_name_plural = "Sales Items"
        indexes = [
            models.Index(fields=["organization", "sale"]),
            models.Index(fields=["organization", "item"]),
        ]

    @property
    def remaining_to_deliver(self):
        return self.quantity_ordered - self.delivered_quantity

    @property
    def remaining_to_return(self):
        return self.delivered_quantity - self.returned_quantity

    def __str__(self):
        return f"{self.sale.sale_number} — {self.item.name} x{self.quantity_ordered}"


class SalesDelivery(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    One dispatch event against a SalesOrder (module spec, Section 6). A
    sale can have several deliveries (partial delivery). Each delivery's
    per-line quantities live on SalesDeliveryItem below; actually issuing
    stock and writing the StockMovement happens in
    apps/sales/services.py::record_delivery (Stage 3) via
    apps.inventory.services.issue_stock — never here.
    """

    delivery_number = models.CharField(
        max_length=20,
        editable=False,
        help_text="Auto-generated (e.g. DEL-2026-0001). Never set by the client.",
    )
    sale = models.ForeignKey(SalesOrder, on_delete=models.PROTECT, related_name="deliveries")
    warehouse = models.ForeignKey("core.Warehouse", on_delete=models.PROTECT, related_name="sales_deliveries")
    delivery_date = models.DateField(default=timezone.localdate)
    delivered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="sales_deliveries"
    )
    delivery_notes = models.TextField(blank=True)

    class Meta:
        db_table = "sales_deliveries"
        verbose_name = "Sales Delivery"
        verbose_name_plural = "Sales Deliveries"
        ordering = ["-delivery_date", "-created_at"]
        indexes = [models.Index(fields=["organization", "sale"])]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "delivery_number"],
                name="uniq_delivery_number_per_org",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.delivery_number:
            with transaction.atomic():
                self.delivery_number = _next_delivery_number(self.organization_id)
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.delivery_number} ({self.sale.sale_number})"


class SalesDeliveryItem(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Quantity of one SalesItem dispatched in one SalesDelivery. Kept as its
    own row (rather than a single "delivered_quantity" bump with no
    per-delivery trail) so each dispatch stays individually auditable —
    same principle as StockMovement being an append-only ledger rather
    than a single running total on Stock.
    """

    delivery = models.ForeignKey(SalesDelivery, on_delete=models.CASCADE, related_name="delivery_items")
    sales_item = models.ForeignKey(SalesItem, on_delete=models.PROTECT, related_name="delivery_items")
    quantity_delivered = _qty_field(validators=[MinValueValidator(Decimal("0.001"))])

    class Meta:
        db_table = "sales_delivery_items"
        verbose_name = "Sales Delivery Item"
        verbose_name_plural = "Sales Delivery Items"
        constraints = [
            models.UniqueConstraint(
                fields=["delivery", "sales_item"],
                name="uniq_sales_item_per_delivery",
            ),
        ]

    def __str__(self):
        return f"{self.delivery.delivery_number} — {self.sales_item.item.name} x{self.quantity_delivered}"


class SalesReturn(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    A customer return against a previously-delivered SalesOrder (module
    spec, Section 7).

    Workflow: REQUESTED -> APPROVED -> PROCESSED, with CANCELLED reachable
    from REQUESTED/APPROVED. Approval alone must never touch stock — only
    PROCESSED does, via apps/sales/services.py::process_sales_return
    (Stage 3) calling apps.inventory.services.receive_stock.
    """

    REQUESTED = "requested"
    APPROVED = "approved"
    PROCESSED = "processed"
    CANCELLED = "cancelled"
    STATUS_CHOICES = [
        (REQUESTED, "Requested"),
        (APPROVED, "Approved"),
        (PROCESSED, "Processed"),
        (CANCELLED, "Cancelled"),
    ]

    GOOD = "good"
    DAMAGED = "damaged"
    DEFECTIVE = "defective"
    EXPIRED = "expired"
    OTHER = "other"
    CONDITION_CHOICES = [
        (GOOD, "Good — resalable"),
        (DAMAGED, "Damaged"),
        (DEFECTIVE, "Defective"),
        (EXPIRED, "Expired"),
        (OTHER, "Other"),
    ]

    return_number = models.CharField(
        max_length=20,
        editable=False,
        help_text="Auto-generated (e.g. SR-2026-0001). Never set by the client.",
    )
    sale = models.ForeignKey(SalesOrder, on_delete=models.PROTECT, related_name="returns")
    # Denormalized from sale.customer for query/filter convenience (module
    # spec lists Customer as its own field) — always set from sale.customer
    # in the serializer/service layer (Stage 3), never client-supplied, so
    # it can't drift from the parent sale's real customer. Nullable for
    # the same reason SalesOrder.customer is: a walk-in sale has none.
    customer = models.ForeignKey(
        "customers.Customer", on_delete=models.PROTECT, related_name="sales_returns", null=True, blank=True
    )
    return_date = models.DateField(default=timezone.localdate)
    reason = models.TextField(blank=True)
    condition = models.CharField(max_length=20, choices=CONDITION_CHOICES, default=GOOD)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=REQUESTED)
    notes = models.TextField(blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="sales_returns_created"
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="sales_returns_approved"
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="sales_returns_processed"
    )
    processed_at = models.DateTimeField(null=True, blank=True)
    # Recorded at process time (module spec addendum — refunds may
    # deduct compensation like transport charges rather than refunding
    # the full return value). The actual money movement back to the
    # customer is a SalesPayment row with is_refund=True linked via
    # related_return below — deduction_amount/notes just explain *why*
    # the refund, if any, was less than the return's full value.
    deduction_amount = _money_field()
    deduction_notes = models.TextField(blank=True)
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="sales_returns_cancelled"
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancel_reason = models.TextField(blank=True)

    class Meta:
        db_table = "sales_returns"
        verbose_name = "Sales Return"
        verbose_name_plural = "Sales Returns"
        ordering = ["-return_date", "-created_at"]
        indexes = [
            models.Index(fields=["organization", "sale"]),
            models.Index(fields=["organization", "status"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "return_number"],
                name="uniq_return_number_per_org",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.return_number:
            with transaction.atomic():
                self.return_number = _next_return_number(self.organization_id)
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.return_number} ({self.sale.sale_number})"


class SalesReturnItem(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    One line of a SalesReturn. `item` is denormalized from
    sales_item.item (module spec lists Item as its own field on the
    return line) purely for query/index convenience — always set from
    sales_item.item, never independently client-supplied.

    Validation that quantity_returned does not exceed the SalesItem's
    remaining returnable quantity (delivered - already returned - already
    pending in other non-cancelled returns) belongs in the serializer/
    service layer (Stage 3), not here, matching how apps.inventory leaves
    "insufficient stock" checks to services.py rather than model clean().
    """

    sales_return = models.ForeignKey(SalesReturn, on_delete=models.CASCADE, related_name="items")
    sales_item = models.ForeignKey(SalesItem, on_delete=models.PROTECT, related_name="return_items")
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="sales_return_items")
    quantity_returned = _qty_field(validators=[MinValueValidator(Decimal("0.001"))])
    condition = models.CharField(max_length=20, choices=SalesReturn.CONDITION_CHOICES, default=SalesReturn.GOOD)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "sales_return_items"
        verbose_name = "Sales Return Item"
        verbose_name_plural = "Sales Return Items"
        constraints = [
            models.UniqueConstraint(
                fields=["sales_return", "sales_item"],
                name="uniq_sales_item_per_return",
            ),
        ]

    def __str__(self):
        return f"{self.sales_return.return_number} — {self.item.name} x{self.quantity_returned}"


class SalesPayment(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    A payment recorded against a SalesOrder (module spec, Section 8).

    Deliberately thin: this is *not* a Khata/general-ledger implementation
    — just a clean, auditable integration point that a future Khata
    module can read from or migrate, per the module spec's explicit
    instruction not to build a parallel accounting system. Recalculating
    SalesOrder.amount_paid/amount_due/payment_status from the sum of
    non-cancelled payments happens in apps/sales/services.py (Stage 3),
    inside the same atomic transaction as the payment write.
    """

    CASH = "cash"
    BANK_TRANSFER = "bank_transfer"
    CHEQUE = "cheque"
    CARD = "card"
    OTHER = "other"
    PAYMENT_METHOD_CHOICES = [
        (CASH, "Cash"),
        (BANK_TRANSFER, "Bank Transfer"),
        (CHEQUE, "Cheque"),
        (CARD, "Card"),
        (OTHER, "Other"),
    ]

    sale = models.ForeignKey(SalesOrder, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField(
        max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )
    # Always a positive amount, same as a normal payment — direction is
    # carried by is_refund, not by sign. apps.sales.services.
    # recalculate_payment_state subtracts refund amounts instead of
    # adding them, so amount_paid/amount_due move the right way when
    # money goes back to the customer (module spec addendum — returns
    # with compensation deductions).
    is_refund = models.BooleanField(default=False)
    related_return = models.ForeignKey(
        SalesReturn, null=True, blank=True, on_delete=models.SET_NULL, related_name="refund_payments",
        help_text="Set only when is_refund is True — the return this refund was issued for.",
    )
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default=CASH)
    payment_date = models.DateField(default=timezone.localdate)
    reference_number = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="sales_payments_recorded"
    )
    is_cancelled = models.BooleanField(
        default=False,
        help_text="A mis-recorded payment is reversed by cancelling it, never by deleting the row.",
    )
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="sales_payments_cancelled"
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancel_reason = models.TextField(blank=True)

    class Meta:
        db_table = "sales_payments"
        verbose_name = "Sales Payment"
        verbose_name_plural = "Sales Payments"
        ordering = ["-payment_date", "-created_at"]
        indexes = [models.Index(fields=["organization", "sale"])]

    def __str__(self):
        return f"{self.sale.sale_number} — {self.amount} ({self.get_payment_method_display()})"


class SalesDocument(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    A customer-provided document (their own invoice/receipt/proof, not
    the ERP-generated invoice) attached to a SalesOrder (module spec,
    Section 12). Mirrors apps.suppliers.SupplierDocument's file-handling
    conventions (local FileSystemStorage under MEDIA_ROOT) rather than
    inventing a second upload mechanism.
    """

    CUSTOMER_INVOICE = "customer_invoice"
    PROOF_OF_DELIVERY = "proof_of_delivery"
    RETURN_PROOF = "return_proof"
    OTHER = "other"
    DOCUMENT_TYPE_CHOICES = [
        (CUSTOMER_INVOICE, "Customer-provided invoice/bill"),
        (PROOF_OF_DELIVERY, "Proof of delivery"),
        (RETURN_PROOF, "Return proof / bill photo"),
        (OTHER, "Other"),
    ]

    sale = models.ForeignKey(SalesOrder, on_delete=models.CASCADE, related_name="documents")
    # Optional — set when this document is specifically the bill/receipt
    # photo captured while processing a return (module spec addendum:
    # asked for, not required, as a fraud deterrent), rather than a
    # general document attached to the sale as a whole.
    sales_return = models.ForeignKey(
        SalesReturn, null=True, blank=True, on_delete=models.SET_NULL, related_name="documents"
    )
    document_type = models.CharField(max_length=20, choices=DOCUMENT_TYPE_CHOICES, default=CUSTOMER_INVOICE)
    file = models.FileField(upload_to="sales/documents/%Y/%m/")
    notes = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="sales_documents_uploaded"
    )

    class Meta:
        db_table = "sales_documents"
        verbose_name = "Sales Document"
        verbose_name_plural = "Sales Documents"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["organization", "sale"])]

    def __str__(self):
        return f"{self.get_document_type_display()} for {self.sale.sale_number}"
