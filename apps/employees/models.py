from datetime import datetime, timedelta
from decimal import Decimal

from django.conf import settings
from django.core.validators import RegexValidator
from django.db import models, transaction
from django.db.models import IntegerField
from django.db.models.functions import Cast, Substr
from django.utils import timezone

from apps.core.models import OrganizationScopedModel, SoftDeleteModel, TimeStampedModel, UUIDModel

phone_validator = RegexValidator(
    regex=r"^\+?[0-9\-\s]{7,20}$",
    message="Enter a valid phone number (digits, spaces, '-' and a leading '+' only).",
)

EMPLOYEE_CODE_PREFIX = "EMP-"


def _next_employee_code(organization_id):
    """
    Next sequential employee_code for an organization, e.g. "EMP-0001".
    Mirrors apps.customers.models._next_customer_code /
    apps.suppliers.models._next_supplier_code exactly — same
    select_for_update-inside-atomic-transaction approach, same reasoning
    for ordering by the cast numeric suffix rather than the raw string.
    """
    last_number = (
        Employee.objects.select_for_update()
        .filter(organization_id=organization_id, employee_code__startswith=EMPLOYEE_CODE_PREFIX)
        .annotate(
            code_number=Cast(Substr("employee_code", len(EMPLOYEE_CODE_PREFIX) + 1), IntegerField())
        )
        .order_by("-code_number")
        .values_list("code_number", flat=True)
        .first()
    )
    next_number = (last_number or 0) + 1
    return f"{EMPLOYEE_CODE_PREFIX}{next_number:04d}"


class Department(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Simple, organization-defined department lookup (Management, Accounts,
    Sales, Purchase, Warehouse, Yard Operations, Transport, Security...).

    Mirrors apps.suppliers.models.SupplierCategory: a small, org-scoped
    lookup table with an `is_active` toggle rather than SoftDeleteModel —
    departments are "deactivated" (hidden from new-employee pickers), not
    archived, so existing employees pointing at one are never orphaned.
    """

    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(
        default=True,
        help_text="Inactive departments cannot be assigned to new employees.",
    )

    class Meta:
        db_table = "employee_departments"
        verbose_name = "Department"
        verbose_name_plural = "Departments"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "name"], name="uniq_department_name_per_org"
            ),
        ]

    def __str__(self):
        return self.name


class Designation(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Simple, organization-defined job role lookup (Manager, Accountant,
    Salesperson, Purchase Staff, Warehouse Worker, Scrap Sorter, Loader,
    Driver, Security, General Worker...). Same shape/rationale as
    Department above.
    """

    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(
        default=True,
        help_text="Inactive designations cannot be assigned to new employees.",
    )

    class Meta:
        db_table = "employee_designations"
        verbose_name = "Designation"
        verbose_name_plural = "Designations"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "name"], name="uniq_designation_name_per_org"
            ),
        ]

    def __str__(self):
        return self.name


class Employee(UUIDModel, TimeStampedModel, SoftDeleteModel, OrganizationScopedModel):
    """
    A person who works at the scrap yard. Built on the same foundation as
    Customer/Supplier — UUID primary key, created_at/updated_at,
    organization scoping, auto-generated code, soft-delete for
    archive/restore instead of a real DELETE (so Attendance rows and any
    future Purchase/Sales `created_by`/`handled_by` references keep
    pointing at a real row).

    `status` (active/inactive) and `is_deleted` (archive) are
    deliberately separate, same distinction as Customer.is_active vs
    Customer.is_deleted: status is a normal "this person is currently not
    working here" toggle a Manager can flip back at any time; is_deleted
    is the archive/soft-delete flag, hidden from the default list and
    restorable.

    Deliberately NOT included yet (see the module brief, "DO NOT build
    these yet"): salary/payroll fields, shift/leave-policy fields,
    biometric/GPS identifiers. `department`/`designation`/`supervisor`
    are ordinary nullable FKs so Payroll and richer HR features can be
    layered on later without touching this schema.
    """

    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    EMPLOYMENT_TYPE_CHOICES = [
        (FULL_TIME, "Full-time"),
        (PART_TIME, "Part-time"),
        (CONTRACT, "Contract"),
    ]

    ACTIVE = "active"
    INACTIVE = "inactive"
    STATUS_CHOICES = [
        (ACTIVE, "Active"),
        (INACTIVE, "Inactive"),
    ]

    # --- Basic information ---------------------------------------------
    employee_code = models.CharField(
        max_length=20,
        editable=False,
        help_text="Auto-generated (e.g. EMP-0001). Never set by the client.",
    )
    full_name = models.CharField(max_length=255)
    photo = models.ImageField(upload_to="employees/photos/%Y/%m/", null=True, blank=True)
    cnic = models.CharField(max_length=20, blank=True, verbose_name="CNIC")
    mobile = models.CharField(max_length=20, validators=[phone_validator])
    whatsapp = models.CharField(max_length=20, blank=True, validators=[phone_validator])
    email = models.EmailField(blank=True, null=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)

    # --- Employment information -----------------------------------------
    joining_date = models.DateField(null=True, blank=True)
    department = models.ForeignKey(
        "employees.Department",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employees",
    )
    designation = models.ForeignKey(
        "employees.Designation",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="employees",
    )
    employment_type = models.CharField(
        max_length=20, choices=EMPLOYMENT_TYPE_CHOICES, default=FULL_TIME
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=ACTIVE)
    supervisor = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="direct_reports",
    )

    # --- Salary / Employee Khata --------------------------------------
    # Deliberately added as plain fields on Employee rather than a
    # separate one-to-one "profile" model — the module brief is explicit
    # that this is a single, sticky, persistent setting per employee
    # ("the ERP must remember Ali is a Daily employee until an
    # authorized user changes it"), not a second employee record. Only
    # the rate field matching `payment_frequency` is normally used, but
    # all four are kept nullable so switching frequency later never
    # loses the previously agreed rate.
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    CUSTOM = "custom"
    PAYMENT_FREQUENCY_CHOICES = [
        (DAILY, "Daily"),
        (WEEKLY, "Weekly"),
        (MONTHLY, "Monthly"),
        (CUSTOM, "Custom"),
    ]
    payment_frequency = models.CharField(
        max_length=10, choices=PAYMENT_FREQUENCY_CHOICES, default=DAILY,
        help_text="Sticky payment arrangement — auto-fills when recording a payment for this employee.",
    )
    daily_rate = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    weekly_rate = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    monthly_salary = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    custom_payment_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    custom_payment_notes = models.TextField(
        blank=True, help_text="Free-text description of the custom pay arrangement."
    )

    # Denormalized, kept in sync exclusively by apps.employees.services
    # (never written directly by a view/serializer) — same
    # "denormalized running balance updated inside the same atomic
    # transaction as the posting" pattern as
    # apps.suppliers.Supplier.current_balance /
    # apps.purchases.services._recognize_payable.
    #
    # current_balance: running Khata balance. Positive = amount the
    # business currently owes this employee (earnings posted but not
    # yet paid out); can go negative if advances paid out exceed
    # earnings/payments posted since. This is the SAME number as the
    # "Balance" column in the module brief's Khata table — every
    # EmployeeLedgerEntry updates it by exactly its own signed amount,
    # nothing more (see EmployeeLedgerEntry docstring for why advance
    # settlement does NOT post a second balance-affecting entry).
    current_balance = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    # outstanding_advance_total: sum of EmployeeAdvance.remaining_amount
    # for this employee — separate from current_balance because the
    # module brief explicitly wants outstanding advances tracked and
    # reported on their own (Sections 8, 12, 19), not merely inferred
    # from a negative running balance.
    outstanding_advance_total = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    last_payment_date = models.DateField(null=True, blank=True)

    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="employees_created",
    )

    class Meta:
        db_table = "employees"
        verbose_name = "Employee"
        verbose_name_plural = "Employees"
        ordering = ["full_name"]
        indexes = [
            models.Index(fields=["organization", "full_name"]),
            models.Index(fields=["organization", "mobile"]),
            models.Index(fields=["organization", "department"]),
            models.Index(fields=["organization", "status"]),
        ]
        constraints = [
            # Conditional on is_deleted=False, same pattern as
            # Customer's phone constraint — an archived employee's mobile
            # number can be reused by a new record without a hard delete.
            models.UniqueConstraint(
                fields=["organization", "mobile"],
                condition=models.Q(is_deleted=False),
                name="uniq_employee_mobile_per_org_active",
            ),
            models.UniqueConstraint(
                fields=["organization", "employee_code"],
                name="uniq_employee_code_per_org",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.employee_code:
            with transaction.atomic():
                self.employee_code = _next_employee_code(self.organization_id)
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.employee_code} — {self.full_name} ({self.organization.name})"


class EmployeeDocument(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Basic employee document attachments (CNIC copy, employment contract,
    other). Deliberately the same shape as
    apps.suppliers.models.SupplierDocument — not a new document-management
    system, just this module reusing the pattern that already exists.
    """

    CNIC_COPY = "cnic_copy"
    EMPLOYMENT_CONTRACT = "employment_contract"
    OTHER = "other"
    DOCUMENT_TYPE_CHOICES = [
        (CNIC_COPY, "CNIC Copy"),
        (EMPLOYMENT_CONTRACT, "Employment Contract"),
        (OTHER, "Other"),
    ]

    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="documents"
    )
    document_type = models.CharField(
        max_length=30, choices=DOCUMENT_TYPE_CHOICES, default=OTHER
    )
    file = models.FileField(upload_to="employees/documents/%Y/%m/")
    notes = models.TextField(blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="employee_documents_uploaded",
    )

    class Meta:
        db_table = "employee_documents"
        verbose_name = "Employee Document"
        verbose_name_plural = "Employee Documents"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["employee", "document_type"]),
        ]

    def __str__(self):
        return f"{self.get_document_type_display()} — {self.employee.full_name}"


class Attendance(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    One row per employee per day. Deliberately basic (per the module
    brief): status is set directly by whoever marks attendance
    (Present/Late/Absent/Half Day/Leave) rather than derived from a
    configured shift-start time — this scrap yard has no shift system yet
    (see "DO NOT build: complex shift management"). `working_hours` is
    computed from check_in/check_out, never stored, so there is nothing
    to keep in sync if either time is edited later.
    """

    PRESENT = "present"
    LATE = "late"
    ABSENT = "absent"
    HALF_DAY = "half_day"
    LEAVE = "leave"
    STATUS_CHOICES = [
        (PRESENT, "Present"),
        (LATE, "Late"),
        (ABSENT, "Absent"),
        (HALF_DAY, "Half Day"),
        (LEAVE, "Leave"),
    ]

    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.CASCADE, related_name="attendance_records"
    )
    date = models.DateField()
    check_in = models.TimeField(null=True, blank=True)
    check_out = models.TimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=PRESENT)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="attendance_marked",
    )

    class Meta:
        db_table = "employee_attendance"
        verbose_name = "Attendance Record"
        verbose_name_plural = "Attendance Records"
        ordering = ["-date"]
        indexes = [
            models.Index(fields=["organization", "date"]),
            models.Index(fields=["organization", "employee", "date"]),
            models.Index(fields=["organization", "status"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "employee", "date"],
                name="uniq_attendance_employee_per_day",
            ),
        ]

    def __str__(self):
        return f"{self.employee.full_name} — {self.date} ({self.get_status_display()})"

    @property
    def working_hours(self):
        """
        Hours between check_in and check_out as a Decimal rounded to 2
        places, or None when either time is missing. Assumes both times
        fall on the same calendar day (a scrap yard shift, not an
        overnight one) — matches the module brief's "basic, not
        corporate" attendance system.
        """
        if not self.check_in or not self.check_out:
            return None
        start = datetime.combine(self.date, self.check_in)
        end = datetime.combine(self.date, self.check_out)
        if end <= start:
            return None
        delta: timedelta = end - start
        return Decimal(delta.total_seconds() / 3600).quantize(Decimal("0.01"))


PAYMENT_METHOD_CHOICES = [
    ("cash", "Cash"),
    ("bank_transfer", "Bank Transfer"),
    ("cheque", "Cheque"),
    ("online", "Online Transfer"),
    ("other", "Other"),
]
"""Own small list rather than importing apps.purchases'/apps.sales' —
neither matches the module brief's exact vocabulary (Cash / Bank /
Cheque / Online transfer / Other), but the *values* deliberately reuse
apps.sales.SalesPayment's spellings ("bank_transfer", "cheque") where
they overlap, so a future Khata/Reports module sees one consistent
payment-method vocabulary rather than three drifting ones."""


class EmployeeAdvance(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    A cash advance given to an employee ahead of their normal
    payment (module brief, Section 8). `remaining_amount` is the
    amount of this specific advance not yet accounted for against a
    later payment — decremented by
    apps.employees.services.record_salary_payment's FIFO settlement
    allocation, never edited directly. The advance itself is posted as
    one ordinary DEBIT EmployeeLedgerEntry (see that model's docstring
    for why settlement does not post a second one).
    """

    OUTSTANDING = "outstanding"
    PARTIALLY_SETTLED = "partially_settled"
    SETTLED = "settled"
    CANCELLED = "cancelled"
    STATUS_CHOICES = [
        (OUTSTANDING, "Outstanding"),
        (PARTIALLY_SETTLED, "Partially Settled"),
        (SETTLED, "Settled"),
        (CANCELLED, "Cancelled"),
    ]

    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.PROTECT, related_name="advances"
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    remaining_amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=OUTSTANDING)
    advance_date = models.DateField(default=timezone.localdate)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default="cash")
    reference = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="employee_advances_recorded",
    )
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="+",
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancel_reason = models.TextField(blank=True)

    class Meta:
        db_table = "employee_advances"
        verbose_name = "Employee Advance"
        verbose_name_plural = "Employee Advances"
        ordering = ["-advance_date", "-created_at"]
        indexes = [
            models.Index(fields=["organization", "employee", "status"]),
            models.Index(fields=["organization", "advance_date"]),
        ]

    def __str__(self):
        return f"{self.employee.full_name} — advance {self.amount} ({self.status})"


class EmployeeLedgerEntry(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    One row per Employee Khata transaction (module brief, Section 3).

    CREDIT entries (EARNING/BONUS/OVERTIME/OTHER_EARNING) simply add
    `amount` to Employee.current_balance.

    DEBIT entries are two-sided: `amount` is the net cash actually
    handed to the employee right now (the receipt's "Net Paid" line),
    while `gross_amount` (default 0) is how much of THIS transaction
    newly recognizes wages the employee hadn't been credited for yet
    (the receipt's "Gross Amount" line). The balance effect of a DEBIT
    entry is `gross_amount - amount`, not simply `-amount`:
      - A daily employee whose day-by-day earnings were already posted
        as their own EARNING credits (module brief's Section 3 worked
        example) needs gross_amount=0 when finally paid — the payment
        is just clearing balance already recognized, so amount alone
        should reduce it.
      - A weekly/monthly employee being paid for a period that was
        never separately accrued needs gross_amount set to that
        period's rate (module brief Section 9's worked example:
        gross_amount=8000, advance_settlement_amount=3000, amount=5000
        nets to a +3000 balance change — exactly recovering the 3000
        advance already debited when it was given, no more, no less).
    `advance_settlement_amount` is informational bookkeeping on top of
    that (it reduces EmployeeAdvance.remaining_amount and appears on
    the receipt) — it does not independently move the balance; its
    effect is already folded into gross_amount vs amount above.

    Posted rows are never deleted or edited (module brief, Sections 16
    and 18): a mistake is corrected with `is_cancelled` (same pattern
    as apps.sales.SalesPayment) via
    apps.employees.services.cancel_ledger_entry, which reverses the
    balance effect in a new atomic step rather than mutating history.
    """

    EARNING = "earning"
    BONUS = "bonus"
    OVERTIME = "overtime"
    OTHER_EARNING = "other_earning"
    SALARY_PAYMENT = "salary_payment"
    ADVANCE = "advance"
    FINE = "fine"
    DEDUCTION = "deduction"
    OTHER_PAYMENT = "other_payment"
    ADJUSTMENT = "adjustment"
    ENTRY_TYPE_CHOICES = [
        (EARNING, "Earning"),
        (BONUS, "Bonus"),
        (OVERTIME, "Overtime"),
        (OTHER_EARNING, "Other Earning"),
        (SALARY_PAYMENT, "Salary / Wage Payment"),
        (ADVANCE, "Advance"),
        (FINE, "Fine"),
        (DEDUCTION, "Deduction"),
        (OTHER_PAYMENT, "Other Payment"),
        (ADJUSTMENT, "Adjustment"),
    ]
    CREDIT_TYPES = {EARNING, BONUS, OVERTIME, OTHER_EARNING}
    DEBIT_TYPES = {SALARY_PAYMENT, ADVANCE, FINE, DEDUCTION, OTHER_PAYMENT}
    # ADJUSTMENT intentionally excluded from both sets — its direction
    # is explicit per-entry (an authorized correction can go either way).

    CREDIT = "credit"
    DEBIT = "debit"
    DIRECTION_CHOICES = [
        (CREDIT, "Credit"),
        (DEBIT, "Debit"),
    ]

    employee = models.ForeignKey(
        "employees.Employee", on_delete=models.PROTECT, related_name="ledger_entries"
    )
    entry_type = models.CharField(max_length=20, choices=ENTRY_TYPE_CHOICES)
    direction = models.CharField(max_length=10, choices=DIRECTION_CHOICES)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    gross_amount = models.DecimalField(
        max_digits=12, decimal_places=2, default=0,
        help_text=(
            "DEBIT entries only. Wages/earning this payment newly recognizes "
            "(module brief's receipt 'Gross Amount' line) — 0 when the "
            "earning was already posted separately as its own EARNING "
            "credit (e.g. a daily employee's day-by-day accruals) and this "
            "row is simply clearing what's already owed. The balance "
            "effect of a DEBIT entry is gross_amount - amount, not just "
            "-amount — see this model's docstring."
        ),
    )
    balance_after = models.DecimalField(
        max_digits=14, decimal_places=2,
        help_text="Employee.current_balance snapshot immediately after this entry posted.",
    )
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, blank=True)
    reference = models.CharField(max_length=100, blank=True)
    notes = models.TextField(blank=True)
    transaction_date = models.DateField(default=timezone.localdate)
    period_label = models.CharField(
        max_length=100, blank=True,
        help_text="Optional free text, e.g. 'August 2026' or 'Week of Aug 4-10'.",
    )
    advance = models.OneToOneField(
        "employees.EmployeeAdvance", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="ledger_entry",
        help_text="Set only on the ADVANCE entry that this row IS — the advance-given posting.",
    )
    advance_settlement_amount = models.DecimalField(
        max_digits=12, decimal_places=2, default=0,
        help_text="Informational only (see model docstring) — how much of this payment settled outstanding advances.",
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="employee_ledger_entries_recorded",
    )
    is_cancelled = models.BooleanField(
        default=False,
        help_text="A mis-recorded entry is reversed by cancelling it, never by deleting the row.",
    )
    cancelled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="+",
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)
    cancel_reason = models.TextField(blank=True)

    class Meta:
        db_table = "employee_ledger_entries"
        verbose_name = "Employee Ledger Entry"
        verbose_name_plural = "Employee Ledger Entries"
        ordering = ["-transaction_date", "-created_at"]
        indexes = [
            models.Index(fields=["organization", "employee", "transaction_date"]),
            models.Index(fields=["organization", "entry_type"]),
            models.Index(fields=["organization", "transaction_date"]),
        ]

    def __str__(self):
        sign = "+" if self.direction == self.CREDIT else "-"
        return f"{self.employee.full_name} — {sign}{self.amount} ({self.get_entry_type_display()})"
