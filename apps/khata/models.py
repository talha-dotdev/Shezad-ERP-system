"""
Khata (financial ledger) module.

Deliberately NOT a general ledger / double-entry system — see the module
brief (Section 29, 33). It answers "who owes us / who do we owe / who
did we pay / who paid us / who borrowed / who did we borrow from /
how much remains / why / who recorded it" for a scrap-yard business.

INTEGRATION DESIGN (Section 28) — important:
    - Customer <-> Sales:   Khata reads apps.sales.models.SalesOrder /
      SalesPayment / SalesReturn directly. It never re-creates a Sale as
      a Khata row. See apps/khata/services.py::get_customer_statement.
    - Supplier <-> Purchases: same, reading apps.purchases.models.
      PurchaseOrder / PurchasePayment / PurchaseReturn. See
      apps/khata/services.py::get_supplier_statement.
    - Customer payments and Supplier payments are therefore recorded
      through the EXISTING apps.sales / apps.purchases payment
      endpoints, not through KhataPayment below — recording them twice
      (once in Sales/Purchases, once again in Khata) is exactly the
      "duplicate transaction" the brief prohibits. KhataPayment exists
      only for the money movements that have no other home: employee
      payments, loan repayments/disbursements, and genuinely
      standalone "other" receipts/payments.
    - Employees: apps.employees.Employee exists, but salary/advance
      fields do not yet (confirmed with the business owner — Payroll is
      still under construction). EmployeeLedgerEntry is therefore fully
      Khata-native for now; it is written so a future Payroll module can
      start writing "salary earned" rows into the same table without a
      schema change (mirrors how SalesPayment/PurchasePayment already
      anticipate a future Khata module).
    - Loans are always separate from Sales/Purchases/Customer/Supplier
      balances (Section 11) — Loan/LoanRepayment/LoanDocument below.
    - Manual adjustments (opening balances, corrections) point at any
      of the four party types via (party_type, party_id) rather than
      four separate adjustment tables, since the shape (account, type,
      amount, date, reason, reference, notes, created_by, reversal) is
      identical across all four (Section 10).
"""
import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from apps.core.models import OrganizationScopedModel, TimeStampedModel, UUIDModel


def _money_field(default="0.00", **kwargs):
    return models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal(default),
        validators=[MinValueValidator(Decimal("0.00"))], **kwargs
    )


# ---------------------------------------------------------------------------
# Shared "which kind of account is this" vocabulary
# ---------------------------------------------------------------------------

class PartyType(models.TextChoices):
    """
    Every Khata-native row (KhataPayment, KhataAdjustment) that isn't
    scoped to a Loan points at one of these existing party tables
    instead of a Khata-owned Party table — reuses
    apps.customers.Customer / apps.suppliers.Supplier exactly as the
    module brief requires ("do NOT create duplicate Customer/Supplier
    systems"), plus LOAN for rows scoped to a Loan (a lender/borrower
    isn't necessarily a Customer/Supplier at all — Section 11).

    NOTE: there is deliberately no EMPLOYEE option here. apps.employees
    owns Employee Khata entirely (EmployeeLedgerEntry, EmployeeAdvance,
    Employee.current_balance) including its own ADJUSTMENT entry type —
    a KhataAdjustment against an employee would silently NOT move
    Employee.current_balance (only apps.employees.services may write
    that field), so it's excluded here rather than left as a trap.
    """
    CUSTOMER = "customer", "Customer"
    SUPPLIER = "supplier", "Supplier"
    LOAN = "loan", "Loan"


PAYMENT_METHOD_CHOICES = [
    ("cash", "Cash"),
    ("bank_transfer", "Bank Transfer"),
    ("cheque", "Cheque"),
    ("online_transfer", "Online Transfer"),
    ("other", "Other"),
]


def _next_sequence_number(model, organization_id, prefix, field="reference_number"):
    """
    Shared "PREFIX-YEAR-0001" number generator, same idea as
    apps.customers.models._next_customer_code / apps.sales's
    _next_sale_number — one small helper here instead of four
    near-identical copies (KhataPayment, KhataAdjustment, Loan receipts,
    LoanRepayment all need one). Callers are responsible for wrapping
    the call + save() in the same transaction.atomic()/select_for_update
    discipline those other modules use, to avoid a race between two
    concurrent creates.
    """
    year = timezone.localdate().year
    full_prefix = f"{prefix}-{year}-"
    last = (
        model.objects.select_for_update()
        .filter(organization_id=organization_id, **{f"{field}__startswith": full_prefix})
        .order_by(f"-{field}")
        .values_list(field, flat=True)
        .first()
    )
    if last:
        try:
            last_n = int(last.rsplit("-", 1)[-1])
        except ValueError:
            last_n = 0
    else:
        last_n = 0
    return f"{full_prefix}{last_n + 1:04d}"


# ---------------------------------------------------------------------------
# Loans (Sections 11-18) — money lent to / borrowed from other people or
# businesses. Always separate from Sales/Purchases/Customer/Supplier.
# ---------------------------------------------------------------------------

class Loan(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    LEND = "lend"       # we give money -> loan receivable
    BORROW = "borrow"   # we take money -> loan payable
    DIRECTION_CHOICES = [
        (LEND, "Money We Lent (Receivable)"),
        (BORROW, "Money We Borrowed (Payable)"),
    ]

    INDIVIDUAL = "individual"
    BUSINESS = "business"
    COUNTERPARTY_TYPE_CHOICES = [
        (INDIVIDUAL, "Individual"),
        (BUSINESS, "Business"),
    ]

    NONE = "none"
    FIXED = "fixed"
    PERCENTAGE = "percentage"
    INTEREST_TYPE_CHOICES = [
        (NONE, "No Interest"),
        (FIXED, "Fixed Amount"),
        (PERCENTAGE, "Simple Percentage"),
    ]

    ACTIVE = "active"
    PARTIALLY_REPAID = "partially_repaid"
    FULLY_REPAID = "fully_repaid"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"
    STATUS_CHOICES = [
        (ACTIVE, "Active"),
        (PARTIALLY_REPAID, "Partially Repaid"),
        (FULLY_REPAID, "Fully Repaid"),
        (OVERDUE, "Overdue"),
        (CANCELLED, "Cancelled"),
    ]

    loan_number = models.CharField(
        max_length=30, editable=False,
        help_text="Auto-generated, e.g. LN-2026-0001. Never set by the client.",
    )
    direction = models.CharField(max_length=10, choices=DIRECTION_CHOICES)

    counterparty_name = models.CharField(max_length=255)
    counterparty_type = models.CharField(max_length=20, choices=COUNTERPARTY_TYPE_CHOICES, default=INDIVIDUAL)
    counterparty_phone = models.CharField(max_length=20, blank=True)
    counterparty_address = models.TextField(blank=True)

    principal_amount = models.DecimalField(
        max_digits=15, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))],
        help_text="Original loan amount. Never edited after creation — see LoanRepayment for changes.",
    )
    loan_date = models.DateField(default=timezone.localdate)
    due_date = models.DateField(null=True, blank=True, help_text="Optional — not every loan has one.")

    interest_type = models.CharField(max_length=20, choices=INTEREST_TYPE_CHOICES, default=NONE)
    interest_value = _money_field(
        help_text="Meaning depends on interest_type: ignored for 'none', a flat Rs amount for "
        "'fixed', a percent (e.g. 5.00 = 5%) for 'percentage'. Never auto-applied unless "
        "interest_type is explicitly set."
    )

    purpose = models.CharField(max_length=255, blank=True)
    reference = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=ACTIVE)

    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancel_reason = models.TextField(blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="loans_created"
    )

    class Meta:
        db_table = "khata_loans"
        verbose_name = "Loan"
        verbose_name_plural = "Loans"
        ordering = ["-loan_date", "-created_at"]
        indexes = [
            models.Index(fields=["organization", "direction"]),
            models.Index(fields=["organization", "status"]),
            models.Index(fields=["organization", "due_date"]),
        ]
        constraints = [
            models.UniqueConstraint(fields=["organization", "loan_number"], name="uniq_loan_number_per_org"),
        ]

    def __str__(self):
        return f"{self.loan_number} — {self.counterparty_name}"

    @property
    def total_interest_amount(self):
        """Simple, non-compounding — Section 17: keep interest optional and simple."""
        if self.interest_type == self.FIXED:
            return self.interest_value
        if self.interest_type == self.PERCENTAGE:
            return (self.principal_amount * self.interest_value / Decimal("100")).quantize(Decimal("0.01"))
        return Decimal("0.00")

    @property
    def total_repayable(self):
        return self.principal_amount + self.total_interest_amount

    @property
    def total_repaid(self):
        total = self.repayments.filter(is_cancelled=False).aggregate(
            total=models.Sum("amount")
        )["total"]
        return total or Decimal("0.00")

    @property
    def outstanding_amount(self):
        return self.total_repayable - self.total_repaid


class LoanRepayment(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    One repayment against a Loan — works for both directions: on a LEND
    loan this is money coming back to us; on a BORROW loan this is money
    we pay out. Direction/sign meaning is inferred from loan.direction,
    never stored twice. Every repayment stays visible in history (Section
    13) — the original Loan.principal_amount is never overwritten.
    """
    loan = models.ForeignKey(Loan, on_delete=models.PROTECT, related_name="repayments")
    amount = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default="cash")
    payment_date = models.DateField(default=timezone.localdate)
    reference = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)

    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="loan_repayments_recorded",
    )
    is_cancelled = models.BooleanField(
        default=False, help_text="A mis-recorded repayment is reversed by cancelling it, never deleted."
    )
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancel_reason = models.TextField(blank=True)

    class Meta:
        db_table = "khata_loan_repayments"
        verbose_name = "Loan Repayment"
        verbose_name_plural = "Loan Repayments"
        ordering = ["-payment_date", "-created_at"]
        indexes = [models.Index(fields=["organization", "loan"])]

    def __str__(self):
        return f"{self.loan.loan_number} — {self.amount} on {self.payment_date}"


def _loan_document_upload_path(instance, filename):
    return f"khata/loan_documents/{instance.organization_id}/{instance.loan_id}/{filename}"


class LoanDocument(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Optional attachment for a loan (agreement, signed paper, ID copy...).
    Same local FileField-under-MEDIA_ROOT pattern as
    apps.suppliers.SupplierDocument / apps.sales.SalesDocument — no new
    storage mechanism (Section 18).
    """
    AGREEMENT = "agreement"
    ID_COPY = "id_copy"
    OTHER = "other"
    DOCUMENT_TYPE_CHOICES = [
        (AGREEMENT, "Agreement / Signed Paper"),
        (ID_COPY, "ID Copy"),
        (OTHER, "Other"),
    ]

    loan = models.ForeignKey(Loan, on_delete=models.CASCADE, related_name="documents")
    document_type = models.CharField(max_length=20, choices=DOCUMENT_TYPE_CHOICES, default=OTHER)
    file = models.FileField(upload_to=_loan_document_upload_path)
    notes = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )

    class Meta:
        db_table = "khata_loan_documents"
        verbose_name = "Loan Document"
        verbose_name_plural = "Loan Documents"
        ordering = ["-created_at"]


# ---------------------------------------------------------------------------
# Khata Payments (Section 7) — employee payments, loan-adjacent "other"
# receipts/payments. Customer/Supplier payments stay in
# apps.sales.SalesPayment / apps.purchases.PurchasePayment.
# ---------------------------------------------------------------------------

class KhataPayment(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    NOTE: this used to also cover employee payments before
    apps.employees grew its own full Salary/Khata implementation
    (EmployeeLedgerEntry.record_credit / record_payment / advances).
    Employee payments now go through that module exclusively — recording
    them here too would be the exact duplicate-transaction problem the
    module brief prohibits (Section 28). KhataPayment is for genuinely
    standalone "other" receivable/payable money movements only —
    anything with an existing owner (Customer/Supplier via Sales/
    Purchases, Employee via apps.employees, Loan via apps.khata.Loan)
    is recorded through that owner instead.
    """
    RECEIVED = "received"
    PAID = "paid"
    DIRECTION_CHOICES = [
        (RECEIVED, "Money Received"),
        (PAID, "Money Paid"),
    ]

    OTHER = "other"
    PAYMENT_TYPE_CHOICES = [
        (OTHER, "Other Receivable/Payable"),
    ]

    payment_number = models.CharField(max_length=30, editable=False, help_text="Auto-generated, e.g. PAY-2026-0001.")
    direction = models.CharField(max_length=10, choices=DIRECTION_CHOICES)
    payment_type = models.CharField(max_length=20, choices=PAYMENT_TYPE_CHOICES, default=OTHER)

    account_name = models.CharField(
        max_length=255, blank=True,
        help_text="Free-text account/person name for this standalone payment.",
    )

    amount = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default="cash")
    payment_date = models.DateField(default=timezone.localdate)
    reference = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)

    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="khata_payments_recorded",
    )
    is_cancelled = models.BooleanField(default=False)
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancel_reason = models.TextField(blank=True)

    class Meta:
        db_table = "khata_payments"
        verbose_name = "Khata Payment"
        verbose_name_plural = "Khata Payments"
        ordering = ["-payment_date", "-created_at"]
        indexes = [
            models.Index(fields=["organization", "payment_type"]),
            models.Index(fields=["organization", "payment_date"]),
        ]
        constraints = [
            models.UniqueConstraint(fields=["organization", "payment_number"], name="uniq_khata_payment_number_per_org"),
        ]

    def __str__(self):
        return f"{self.payment_number} — {self.amount} ({self.get_direction_display()})"


# ---------------------------------------------------------------------------
# Employee Khata (Section 6) — NOTE: this used to be a Khata-native model
# here, back when Payroll didn't exist yet. apps.employees now has its
# own full Employee Ledger/Salary implementation (EmployeeLedgerEntry,
# EmployeeAdvance, Employee.current_balance) — Khata reads that directly
# via apps.khata.services.get_employee_statement, exactly the same
# "read the owning app's data, never duplicate it" pattern already used
# for Customer Khata (reads apps.sales) and Supplier Khata (reads
# apps.purchases). There is no Employee-Khata-specific model in this
# file anymore.


# ---------------------------------------------------------------------------
# Manual Adjustments (Section 10) — opening balances, corrections, credit/
# debit adjustments against any of the four party types. Reversal, not
# silent edit/delete (Section 26).
# ---------------------------------------------------------------------------

class KhataAdjustment(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    OPENING_BALANCE = "opening_balance"
    CORRECTION = "correction"
    CREDIT_ADJUSTMENT = "credit_adjustment"   # reduces what the party owes us (or increases what we owe them)
    DEBIT_ADJUSTMENT = "debit_adjustment"     # increases what the party owes us (or reduces what we owe them)
    ADJUSTMENT_TYPE_CHOICES = [
        (OPENING_BALANCE, "Opening Balance"),
        (CORRECTION, "Correction"),
        (CREDIT_ADJUSTMENT, "Credit Adjustment"),
        (DEBIT_ADJUSTMENT, "Debit Adjustment"),
    ]

    adjustment_number = models.CharField(max_length=30, editable=False, help_text="Auto-generated, e.g. ADJ-2026-0001.")
    party_type = models.CharField(max_length=20, choices=PartyType.choices)
    party_id = models.UUIDField(help_text="PK of the Customer/Supplier/Employee/Loan this adjustment targets.")
    # Denormalized display name so lists/statements don't need to
    # cross-app-fetch four different tables just to render a label —
    # same "denormalize for read convenience" reasoning as
    # SalesReturn.customer.
    party_display_name = models.CharField(max_length=255)

    adjustment_type = models.CharField(max_length=25, choices=ADJUSTMENT_TYPE_CHOICES)
    amount = models.DecimalField(max_digits=15, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    adjustment_date = models.DateField(default=timezone.localdate)
    reason = models.TextField()
    reference = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="khata_adjustments_created",
    )

    # Reversal, never delete/edit (Section 10, 26): a reversed adjustment
    # stays in the table with is_reversed=True; the reversal itself is a
    # new KhataAdjustment row of the opposite type pointing back here.
    is_reversed = models.BooleanField(default=False)
    reversed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    reversed_at = models.DateTimeField(null=True, blank=True)
    reversal_reason = models.TextField(blank=True)
    reverses = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="reversed_by_entry",
        help_text="Set on the reversal row, pointing back at the adjustment it reverses.",
    )

    class Meta:
        db_table = "khata_adjustments"
        verbose_name = "Khata Adjustment"
        verbose_name_plural = "Khata Adjustments"
        ordering = ["-adjustment_date", "-created_at"]
        indexes = [
            models.Index(fields=["organization", "party_type", "party_id"]),
            models.Index(fields=["organization", "adjustment_type"]),
        ]
        constraints = [
            models.UniqueConstraint(fields=["organization", "adjustment_number"], name="uniq_khata_adjustment_number_per_org"),
        ]

    def __str__(self):
        return f"{self.adjustment_number} — {self.party_display_name} ({self.get_adjustment_type_display()})"
