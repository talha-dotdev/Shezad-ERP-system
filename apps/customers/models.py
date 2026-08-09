from django.conf import settings
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models, transaction
from django.db.models import IntegerField
from django.db.models.functions import Cast, Substr

from apps.core.models import OrganizationScopedModel, SoftDeleteModel, TimeStampedModel, UUIDModel

phone_validator = RegexValidator(
    regex=r"^\+?[0-9\-\s]{7,20}$",
    message="Enter a valid phone number (digits, spaces, '-' and a leading '+' only).",
)

CUSTOMER_CODE_PREFIX = "CUST-"


def _next_customer_code(organization_id):
    """
    Next sequential customer_code for an organization, e.g. "CUST-0001",
    "CUST-0002". Must be called from inside the same `transaction.atomic()`
    block that ultimately saves the new row — see Customer.save() — so the
    `select_for_update()` lock below is actually held until the new row
    commits, which is what prevents two concurrent creates from computing
    the same next number.

    Ordering by the numeric suffix (via Cast+Substr) rather than the raw
    string is deliberate: past 4 digits, "CUST-10000" sorts before
    "CUST-9999" as a string, which would silently reuse a number.
    """
    last_number = (
        Customer.objects.select_for_update()
        .filter(organization_id=organization_id, customer_code__startswith=CUSTOMER_CODE_PREFIX)
        .annotate(
            code_number=Cast(Substr("customer_code", len(CUSTOMER_CODE_PREFIX) + 1), IntegerField())
        )
        .order_by("-code_number")
        .values_list("code_number", flat=True)
        .first()
    )
    next_number = (last_number or 0) + 1
    return f"{CUSTOMER_CODE_PREFIX}{next_number:04d}"


class Customer(UUIDModel, TimeStampedModel, SoftDeleteModel, OrganizationScopedModel):
    """
    A person or business the organization sells to (Phase 2: Customers
    module). Built on the same foundation as every other table — UUID
    primary key, created_at/updated_at, organization scoping — plus
    SoftDeleteModel so "delete" from the UI archives the record instead of
    removing it (required: past invoices/ledger entries must keep pointing
    at a real row once Sales/Ledger modules are built in a later phase).

    `is_active` and `is_deleted` are deliberately separate concepts:
      - is_active: a normal business toggle ("this customer is currently
        inactive" — e.g. they moved away) that a Manager can flip back at
        any time and that still shows up in the main list by default.
      - is_deleted: the archive/soft-delete flag from SoftDeleteModel —
        hidden from the default list, restorable via the `restore` action.

    Current Balance is intentionally NOT a stored field here. It isn't
    implemented yet because there is nothing to compute it from — Sales
    and Khata (payments/ledger) don't exist yet. Rather than invent
    accounting logic prematurely or fake a number, the API exposes
    `current_balance` as a read-only computed value (see
    CustomerSerializer) that today simply equals `opening_balance`. Once
    Sales/Khata exist, that computation becomes
    opening_balance + sum(sale debits) - sum(payment credits) —
    a serializer/service-layer change, not a schema change here.
    """

    INDIVIDUAL = "individual"
    BUSINESS = "business"
    CUSTOMER_TYPE_CHOICES = [
        (INDIVIDUAL, "Individual"),
        (BUSINESS, "Business"),
    ]

    RETAIL = "retail"
    WHOLESALE = "wholesale"
    DISTRIBUTOR = "distributor"
    CONTRACTOR = "contractor"
    CORPORATE = "corporate"
    OTHER = "other"
    CATEGORY_CHOICES = [
        (RETAIL, "Retail"),
        (WHOLESALE, "Wholesale"),
        (DISTRIBUTOR, "Distributor"),
        (CONTRACTOR, "Contractor"),
        (CORPORATE, "Corporate"),
        (OTHER, "Other"),
    ]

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

    RECEIVABLE = "receivable"
    ADVANCE = "advance"
    OPENING_BALANCE_TYPE_CHOICES = [
        (RECEIVABLE, "Receivable"),
        (ADVANCE, "Advance"),
    ]

    # --- Customer information ---------------------------------------
    customer_code = models.CharField(
        max_length=20,
        editable=False,
        help_text="Auto-generated (e.g. CUST-0001). Never set by the client.",
    )
    name = models.CharField(max_length=255)
    customer_type = models.CharField(
        max_length=20, choices=CUSTOMER_TYPE_CHOICES, default=INDIVIDUAL
    )
    company_name = models.CharField(
        max_length=255, blank=True, help_text="Relevant when customer_type is 'business'."
    )
    phone = models.CharField(max_length=20, validators=[phone_validator])
    alternate_phone = models.CharField(
        max_length=20, blank=True, validators=[phone_validator]
    )
    whatsapp = models.CharField(max_length=20, blank=True, validators=[phone_validator])
    email = models.EmailField(blank=True, null=True)
    cnic = models.CharField(max_length=20, blank=True, verbose_name="CNIC")
    ntn = models.CharField(max_length=20, blank=True, verbose_name="NTN")
    city = models.CharField(max_length=100, blank=True)
    province = models.CharField(max_length=100, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)

    # --- Business information -----------------------------------------
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default=RETAIL)
    payment_terms = models.CharField(max_length=20, choices=PAYMENT_TERMS_CHOICES, default=CASH)
    credit_limit = models.DecimalField(
        max_digits=12, decimal_places=2, default=0, validators=[MinValueValidator(0)]
    )
    is_active = models.BooleanField(default=True)

    # --- Opening account -------------------------------------------------
    opening_balance = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Customer's existing balance at the time they were added to the ERP.",
    )
    opening_balance_type = models.CharField(
        max_length=20,
        choices=OPENING_BALANCE_TYPE_CHOICES,
        default=RECEIVABLE,
        help_text="Receivable: customer owes this amount. Advance: customer has pre-paid this amount.",
    )

    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="customers_created",
    )

    class Meta:
        db_table = "customers"
        verbose_name = "Customer"
        verbose_name_plural = "Customers"
        ordering = ["name"]
        indexes = [
            models.Index(fields=["organization", "name"]),
            models.Index(fields=["organization", "phone"]),
            models.Index(fields=["organization", "category"]),
            models.Index(fields=["organization", "customer_type"]),
        ]
        constraints = [
            # Conditional on is_deleted=False (same pattern as
            # Warehouse's "one main warehouse" constraint in apps/core) so
            # an archived customer's phone number can be reused by a new
            # record without needing a hard delete.
            models.UniqueConstraint(
                fields=["organization", "phone"],
                condition=models.Q(is_deleted=False),
                name="uniq_customer_phone_per_org_active",
            ),
            models.UniqueConstraint(
                fields=["organization", "customer_code"],
                name="uniq_customer_code_per_org",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.customer_code:
            # Lock held for the whole transaction (generation + insert)
            # so two concurrent creates can't compute the same code —
            # see _next_customer_code's docstring.
            with transaction.atomic():
                self.customer_code = _next_customer_code(self.organization_id)
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.customer_code} — {self.name} ({self.organization.name})"
