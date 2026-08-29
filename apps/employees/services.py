"""
Employee Salary / Khata business logic.

This is the ONLY module allowed to write to:
  - Employee.current_balance / outstanding_advance_total / last_payment_date
  - EmployeeAdvance.remaining_amount / status

Views/serializers must call these functions rather than mutating those
fields directly — same discipline apps.purchases.services and
apps.inventory.services already established for Supplier.current_balance
and Stock.

Every posting function is atomic and select_for_update()-guarded on the
Employee row, mirroring apps.purchases.services.record_purchase_payment
exactly. See EmployeeLedgerEntry's model docstring for the design
decision that advance settlement is informational bookkeeping only and
never posts a second balance-affecting ledger row.
"""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Employee, EmployeeAdvance, EmployeeLedgerEntry


def _as_amount(value, field="amount"):
    try:
        amount = Decimal(value)
    except Exception:
        raise ValidationError({field: "Enter a valid amount."})
    if amount <= 0:
        raise ValidationError({field: "Amount must be greater than zero."})
    return amount


# ---------------------------------------------------------------------------
# Earnings (credits) — daily/weekly/monthly earning accrual, bonus,
# overtime, other earning, or a credit-direction adjustment.
# ---------------------------------------------------------------------------

def record_credit(
    *, employee, entry_type, amount, transaction_date=None, period_label="",
    payment_method="", reference="", notes="", user=None,
):
    if entry_type not in EmployeeLedgerEntry.CREDIT_TYPES and entry_type != EmployeeLedgerEntry.ADJUSTMENT:
        raise ValidationError({"entry_type": f"'{entry_type}' is not a credit entry type."})
    amount = _as_amount(amount)

    with transaction.atomic():
        employee = Employee.objects.select_for_update().get(pk=employee.pk)
        employee.current_balance = employee.current_balance + amount
        employee.save(update_fields=["current_balance", "updated_at"])

        entry = EmployeeLedgerEntry.objects.create(
            organization=employee.organization,
            employee=employee,
            entry_type=entry_type,
            direction=EmployeeLedgerEntry.CREDIT,
            amount=amount,
            balance_after=employee.current_balance,
            payment_method=payment_method,
            reference=reference,
            notes=notes,
            transaction_date=transaction_date or timezone.localdate(),
            period_label=period_label,
            recorded_by=user,
        )
        return entry


# ---------------------------------------------------------------------------
# Advances
# ---------------------------------------------------------------------------

def record_advance(
    *, employee, amount, advance_date=None, payment_method="cash", reference="", notes="", user=None,
):
    """Creates the EmployeeAdvance header AND the single DEBIT ledger
    entry that represents cash actually leaving the business now."""
    amount = _as_amount(amount)
    advance_date = advance_date or timezone.localdate()

    with transaction.atomic():
        employee = Employee.objects.select_for_update().get(pk=employee.pk)

        advance = EmployeeAdvance.objects.create(
            organization=employee.organization,
            employee=employee,
            amount=amount,
            remaining_amount=amount,
            status=EmployeeAdvance.OUTSTANDING,
            advance_date=advance_date,
            payment_method=payment_method,
            reference=reference,
            notes=notes,
            recorded_by=user,
        )

        employee.current_balance = employee.current_balance - amount
        employee.outstanding_advance_total = employee.outstanding_advance_total + amount
        employee.save(update_fields=["current_balance", "outstanding_advance_total", "updated_at"])

        entry = EmployeeLedgerEntry.objects.create(
            organization=employee.organization,
            employee=employee,
            entry_type=EmployeeLedgerEntry.ADVANCE,
            direction=EmployeeLedgerEntry.DEBIT,
            amount=amount,
            balance_after=employee.current_balance,
            payment_method=payment_method,
            reference=reference,
            notes=notes,
            transaction_date=advance_date,
            advance=advance,
            recorded_by=user,
        )
        return advance, entry


def _allocate_advance_settlement(*, employee, amount, user=None):
    """FIFO (oldest advance_date first) allocation of `amount` across this
    employee's outstanding/partially-settled advances. Locks each
    EmployeeAdvance row it touches. Raises ValidationError if `amount`
    exceeds the employee's total outstanding advance. Returns a list of
    (advance, applied_amount) for the caller to report back (e.g. on a
    receipt)."""
    if amount <= 0:
        return []

    advances = list(
        EmployeeAdvance.objects.select_for_update()
        .filter(
            organization=employee.organization,
            employee=employee,
            status__in=[EmployeeAdvance.OUTSTANDING, EmployeeAdvance.PARTIALLY_SETTLED],
        )
        .order_by("advance_date", "created_at")
    )
    total_available = sum((a.remaining_amount for a in advances), Decimal("0.00"))
    if amount > total_available:
        raise ValidationError(
            {"advance_settlement_amount": f"Exceeds outstanding advance total of {total_available}."}
        )

    remaining_to_allocate = amount
    applied = []
    for advance in advances:
        if remaining_to_allocate <= 0:
            break
        take = min(advance.remaining_amount, remaining_to_allocate)
        advance.remaining_amount = advance.remaining_amount - take
        advance.status = (
            EmployeeAdvance.SETTLED if advance.remaining_amount == 0 else EmployeeAdvance.PARTIALLY_SETTLED
        )
        advance.save(update_fields=["remaining_amount", "status", "updated_at"])
        remaining_to_allocate -= take
        applied.append((advance, take))
    return applied


# ---------------------------------------------------------------------------
# Payments (debits) — salary/wage payout, fine, deduction, other payment,
# or a debit-direction adjustment. Optionally settles outstanding
# advances in the same transaction.
# ---------------------------------------------------------------------------

def record_salary_payment(
    *, employee, entry_type, amount, payment_method, transaction_date=None, period_label="",
    reference="", notes="", gross_amount=0, advance_settlement_amount=0, user=None,
):
    """
    `amount` is the NET cash actually handed to the employee for this
    event (the receipt's "Net Paid" line). `gross_amount` (default 0)
    is how much of this transaction newly recognizes wages not already
    posted as an EARNING credit — pass 0 for a payment that's simply
    clearing balance already accrued (e.g. a daily employee paid after
    their day-by-day earnings were logged separately), or the period's
    rate for a weekly/monthly payment being recognized for the first
    time now. `advance_settlement_amount` is informational bookkeeping
    against EmployeeAdvance rows on top of that — see
    EmployeeLedgerEntry's model docstring for the full worked math.
    """
    if entry_type not in EmployeeLedgerEntry.DEBIT_TYPES and entry_type != EmployeeLedgerEntry.ADJUSTMENT:
        raise ValidationError({"entry_type": f"'{entry_type}' is not a debit entry type."})
    amount = _as_amount(amount)
    gross_amount = Decimal(gross_amount or 0)
    if gross_amount < 0:
        raise ValidationError({"gross_amount": "Cannot be negative."})
    advance_settlement_amount = Decimal(advance_settlement_amount or 0)
    if advance_settlement_amount < 0:
        raise ValidationError({"advance_settlement_amount": "Cannot be negative."})
    if advance_settlement_amount > gross_amount and gross_amount > 0:
        raise ValidationError(
            {"advance_settlement_amount": "Cannot exceed the gross amount it's being deducted from."}
        )
    if entry_type in {EmployeeLedgerEntry.FINE, EmployeeLedgerEntry.DEDUCTION} and gross_amount:
        raise ValidationError({"gross_amount": f"'{entry_type}' entries don't recognize new earnings."})
    transaction_date = transaction_date or timezone.localdate()

    with transaction.atomic():
        employee = Employee.objects.select_for_update().get(pk=employee.pk)

        applied = []
        if advance_settlement_amount > 0:
            applied = _allocate_advance_settlement(
                employee=employee, amount=advance_settlement_amount, user=user
            )
            employee.outstanding_advance_total = max(
                Decimal("0.00"), employee.outstanding_advance_total - advance_settlement_amount
            )

        # See EmployeeLedgerEntry docstring: a DEBIT's balance effect is
        # (newly recognized earnings) minus (net cash paid now), not
        # simply -amount.
        employee.current_balance = employee.current_balance + gross_amount - amount
        employee.last_payment_date = transaction_date
        employee.save(
            update_fields=["current_balance", "outstanding_advance_total", "last_payment_date", "updated_at"]
        )

        entry = EmployeeLedgerEntry.objects.create(
            organization=employee.organization,
            employee=employee,
            entry_type=entry_type,
            direction=EmployeeLedgerEntry.DEBIT,
            amount=amount,
            gross_amount=gross_amount,
            balance_after=employee.current_balance,
            payment_method=payment_method,
            reference=reference,
            notes=notes,
            transaction_date=transaction_date,
            period_label=period_label,
            advance_settlement_amount=advance_settlement_amount,
            recorded_by=user,
        )
        return entry, applied


# ---------------------------------------------------------------------------
# Cancellation (reversal, never deletion — module brief Sections 16/18)
# ---------------------------------------------------------------------------

def cancel_ledger_entry(*, entry, user=None, reason=""):
    """Reverses the balance effect of a posted entry and marks it
    cancelled — the row itself is never deleted or edited. Entries that
    settled part of an advance cannot be cancelled this way (the
    allocation across possibly several EmployeeAdvance rows isn't safely
    reversible); post a correcting ADJUSTMENT instead. An ADVANCE entry
    can only be cancelled while its advance is still fully outstanding
    (nothing settled against it yet)."""
    if entry.is_cancelled:
        raise ValidationError({"entry": "This entry is already cancelled."})
    if entry.advance_settlement_amount:
        raise ValidationError(
            {"entry": "This payment settled part of an advance and cannot be cancelled directly — post a correcting adjustment instead."}
        )

    with transaction.atomic():
        employee = Employee.objects.select_for_update().get(pk=entry.employee_id)

        if entry.entry_type == EmployeeLedgerEntry.ADVANCE and entry.advance_id:
            advance = EmployeeAdvance.objects.select_for_update().get(pk=entry.advance_id)
            if advance.remaining_amount != advance.amount:
                raise ValidationError(
                    {"entry": "This advance has already been partly or fully settled and cannot be cancelled directly."}
                )
            advance.status = EmployeeAdvance.CANCELLED
            advance.cancelled_by = user
            advance.cancelled_at = timezone.now()
            advance.cancel_reason = reason
            advance.save(update_fields=["status", "cancelled_by", "cancelled_at", "cancel_reason", "updated_at"])
            employee.outstanding_advance_total = max(
                Decimal("0.00"), employee.outstanding_advance_total - advance.amount
            )

        # Reverse exactly the balance delta this entry originally applied
        # (see EmployeeLedgerEntry docstring for why a DEBIT's delta is
        # gross_amount - amount, not just -amount).
        if entry.direction == EmployeeLedgerEntry.DEBIT:
            delta = entry.amount - entry.gross_amount
        else:
            delta = -entry.amount
        employee.current_balance = employee.current_balance + delta
        employee.save(update_fields=["current_balance", "outstanding_advance_total", "updated_at"])

        entry.is_cancelled = True
        entry.cancelled_by = user
        entry.cancelled_at = timezone.now()
        entry.cancel_reason = reason
        entry.save(update_fields=["is_cancelled", "cancelled_by", "cancelled_at", "cancel_reason", "updated_at"])
        return entry
