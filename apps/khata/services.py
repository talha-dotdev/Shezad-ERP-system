"""
Khata business logic.

Write side: record_khata_payment, create_adjustment/reverse_adjustment,
disburse_loan, record_loan_repayment/cancel_loan_repayment, cancel_loan.
Every write goes through transaction.atomic() + an AuditLog row, same
discipline apps.sales.services / apps.purchases.services already use.
Nothing here mutates a posted financial row in place — corrections are
cancel/reverse + a new row (module brief Section 10, 26).

Read side: get_customer_statement / get_supplier_statement /
get_employee_statement / get_loan_statement build a single chronological
list of ledger rows by READING existing Sales/Purchases/Employees data
plus Khata-native rows — never by duplicating a Sale/Purchase/salary
posting into a Khata table (module brief Section 4, 5, 6, 28).
get_employee_statement in particular reads apps.employees'
EmployeeLedgerEntry/EmployeeAdvance directly (that app owns Employee
Khata entirely, including its own record_credit/record_payment/advance
endpoints — see apps/employees/services.py), the same way Customer/
Supplier statements read apps.sales/apps.purchases.
get_dashboard_summary / get_loan_dashboard_summary aggregate real DB
data only, never hardcoded figures (Section 3, 15).
"""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.core.models import AuditLog
from apps.core.settings_registry import get_setting_value

from .models import (
    KhataAdjustment,
    KhataPayment,
    Loan,
    LoanRepayment,
    PartyType,
    _next_sequence_number,
)

ZERO = Decimal("0.00")


def _write_audit(*, organization, actor, action_type, entity_table, entity_id, after_value, before_value=None, reason=""):
    """
    Thin wrapper around the existing apps.core.models.AuditLog — same
    table every other module writes to, nothing new. `actor` may be None
    only for system-run migrations/backfills; interactive calls must
    always pass the acting user (enforced by views.py, not here, mirroring
    how apps.sales/apps.purchases leave that check to the view layer).
    """
    if actor is None:
        return None
    return AuditLog.objects.create(
        organization=organization,
        actor=actor,
        action_type=action_type,
        entity_table=entity_table,
        entity_id=entity_id,
        before_value=before_value,
        after_value=after_value,
        reason=reason,
    )


# ---------------------------------------------------------------------------
# Khata Payments (Section 7) — standalone "other" money movements only.
# Customer/Supplier payments go through apps.sales/apps.purchases;
# Employee payments go through apps.employees (record_credit/
# record_payment/advances). This module never creates a second row for
# money that already has an owner (Section 28).
# ---------------------------------------------------------------------------

def record_khata_payment(
    *, organization, direction, payment_type, amount, payment_method,
    payment_date=None, reference="", notes="", account_name="", user=None,
):
    amount = Decimal(amount)
    if amount <= 0:
        raise ValidationError({"amount": "Payment amount must be greater than zero."})
    if not account_name:
        raise ValidationError({"account_name": "Provide an account/person name for this payment."})

    with transaction.atomic():
        payment_number = _next_sequence_number(
            KhataPayment,
            organization.id,
            get_setting_value(organization, "khata.payment_numbering_prefix", default="PAY"),
            field="payment_number",
        )
        payment = KhataPayment.objects.create(
            organization=organization,
            payment_number=payment_number,
            direction=direction,
            payment_type=payment_type,
            account_name=account_name,
            amount=amount,
            payment_method=payment_method,
            payment_date=payment_date or timezone.localdate(),
            reference=reference,
            notes=notes,
            recorded_by=user,
        )
        _write_audit(
            organization=organization, actor=user, action_type=AuditLog.ACTION_CREATE,
            entity_table="khata_payments", entity_id=payment.id,
            after_value={"amount": str(amount), "direction": direction, "payment_type": payment_type},
        )
    return payment


def cancel_khata_payment(*, payment, reason="", user=None):
    if payment.is_cancelled:
        raise ValidationError({"status": "This payment is already cancelled."})
    with transaction.atomic():
        before = {"is_cancelled": payment.is_cancelled}
        payment.is_cancelled = True
        payment.cancelled_by = user
        payment.cancelled_at = timezone.now()
        payment.cancel_reason = reason
        payment.save(update_fields=["is_cancelled", "cancelled_by", "cancelled_at", "cancel_reason", "updated_at"])
        _write_audit(
            organization=payment.organization, actor=user, action_type=AuditLog.ACTION_CANCEL,
            entity_table="khata_payments", entity_id=payment.id,
            before_value=before, after_value={"is_cancelled": True}, reason=reason,
        )
    return payment


# ---------------------------------------------------------------------------
# Employee Khata (Section 6) — READ ONLY. apps.employees fully owns
# Employee Khata: EmployeeLedgerEntry, EmployeeAdvance,
# Employee.current_balance, and the write-side services
# (record_credit/record_salary_payment/record_advance/
# cancel_ledger_entry — see apps/employees/services.py). This mirrors
# get_customer_statement/get_supplier_statement exactly: Khata reads the
# owning app's data and never duplicates it (Section 28).
# ---------------------------------------------------------------------------

def get_employee_outstanding(employee):
    """
    Positive = business owes the employee. apps.employees.services keeps
    Employee.current_balance correct on every write (see that module's
    docstrings) — this is just a thin, named accessor so Khata callers
    don't need to know the field lives on a different app's model.
    """
    return employee.current_balance


def get_employee_statement(employee, date_from=None, date_to=None):
    """
    Chronological rows built from apps.employees.EmployeeLedgerEntry —
    the real Employee Khata ledger (earnings, advances, salary/wage
    payments, fines, deductions, adjustments), each already carrying a
    `balance_after` snapshot from when it posted. Same row shape
    (date/type/reference/description/debit/credit/balance) as
    get_customer_statement/get_supplier_statement so the frontend's
    StatementTable component works unchanged across all three.
    """
    from apps.employees.models import EmployeeLedgerEntry

    entries = EmployeeLedgerEntry.objects.filter(employee=employee, is_cancelled=False).select_related("recorded_by")
    if date_from:
        entries = entries.filter(transaction_date__gte=date_from)
    if date_to:
        entries = entries.filter(transaction_date__lte=date_to)

    rows = []
    for e in entries.order_by("transaction_date", "created_at"):
        is_credit = e.direction == EmployeeLedgerEntry.CREDIT
        rows.append({
            "date": e.transaction_date,
            "type": e.get_entry_type_display(),
            "reference": e.reference,
            "description": e.period_label or e.get_entry_type_display(),
            "debit": ZERO if is_credit else e.amount,
            "credit": e.amount if is_credit else ZERO,
            "balance": e.balance_after,
            "source": "employee_ledger_entry",
            "source_id": e.id,
            "recorded_by": e.recorded_by_id,
        })

    closing_balance = rows[-1]["balance"] if rows else employee.current_balance
    return {
        "employee_id": employee.id,
        "employee_name": employee.full_name,
        "rows": rows,
        "closing_balance": closing_balance,
        "closing_balance_label": "Owed to Employee" if closing_balance > 0 else ("Overpaid / Employee Owes" if closing_balance < 0 else "Settled"),
    }


# ---------------------------------------------------------------------------
# Manual Adjustments (Section 10)
# ---------------------------------------------------------------------------

# Whether an adjustment INCREASES the tracked outstanding amount for a
# given party type, or decreases it. Centralized here so
# get_customer_statement / get_supplier_statement / get_employee_statement
# / reverse_adjustment all agree on the same semantics — this exact
# inconsistency (each statement re-deriving its own debit/credit mapping)
# previously let a reversal fail to actually cancel its original entry.
#
# CREDIT_ADJUSTMENT / DEBIT_ADJUSTMENT carry an explicit, fixed meaning
# from KhataAdjustment's own docstring: CREDIT_ADJUSTMENT "reduces what
# the party owes us (or increases what we owe them)"; DEBIT_ADJUSTMENT is
# the opposite. So for a receivable-style party (Customer — money flows
# TOWARD the business), CREDIT_ADJUSTMENT decreases the balance and
# DEBIT_ADJUSTMENT increases it. For a payable-style party (Supplier —
# money flows FROM the business), it's reversed: CREDIT_ADJUSTMENT
# increases the balance and DEBIT_ADJUSTMENT decreases it.
#
# OPENING_BALANCE / CORRECTION don't carry their own sign — they default
# to "increases the balance" (the common case: recording a previously
# unrecorded amount owed), regardless of party direction.
_RECEIVABLE_STYLE = {PartyType.CUSTOMER, PartyType.LOAN}
_PAYABLE_STYLE = {PartyType.SUPPLIER}


def _adjustment_increases_balance(adjustment_type, party_type):
    is_receivable_style = party_type in _RECEIVABLE_STYLE
    if adjustment_type == KhataAdjustment.CREDIT_ADJUSTMENT:
        return not is_receivable_style
    if adjustment_type == KhataAdjustment.DEBIT_ADJUSTMENT:
        return is_receivable_style
    return True  # OPENING_BALANCE, CORRECTION


_PARTY_MODEL_MAP = None  # lazily built to avoid app-loading-order issues


def _resolve_party(party_type, party_id):
    global _PARTY_MODEL_MAP
    if _PARTY_MODEL_MAP is None:
        from apps.customers.models import Customer
        from apps.suppliers.models import Supplier
        _PARTY_MODEL_MAP = {
            PartyType.CUSTOMER: Customer,
            PartyType.SUPPLIER: Supplier,
            PartyType.LOAN: Loan,
        }
    model = _PARTY_MODEL_MAP.get(party_type)
    if model is None:
        raise ValidationError({"party_type": "Unknown party type."})
    try:
        return model.objects.get(pk=party_id)
    except model.DoesNotExist:
        raise ValidationError({"party_id": "No matching record found for this party_type."})


def create_adjustment(
    *, organization, party_type, party_id, adjustment_type, amount, reason,
    adjustment_date=None, reference="", notes="", user=None,
):
    amount = Decimal(amount)
    if amount <= 0:
        raise ValidationError({"amount": "Amount must be greater than zero."})
    if not reason:
        raise ValidationError({"reason": "A reason is required for every adjustment."})

    party = _resolve_party(party_type, party_id)
    if getattr(party, "organization_id", None) != organization.id:
        raise ValidationError({"party_id": "This record does not belong to your organization."})
    display_name = getattr(party, "name", None) or getattr(party, "company_name", None) \
        or getattr(party, "full_name", None) or getattr(party, "counterparty_name", None) or str(party.pk)

    with transaction.atomic():
        number = _next_sequence_number(
            KhataAdjustment,
            organization.id,
            get_setting_value(organization, "khata.adjustment_numbering_prefix", default="ADJ"),
            field="adjustment_number",
        )
        adjustment = KhataAdjustment.objects.create(
            organization=organization,
            adjustment_number=number,
            party_type=party_type,
            party_id=party_id,
            party_display_name=display_name,
            adjustment_type=adjustment_type,
            amount=amount,
            adjustment_date=adjustment_date or timezone.localdate(),
            reason=reason,
            reference=reference,
            notes=notes,
            created_by=user,
        )
        _write_audit(
            organization=organization, actor=user, action_type=AuditLog.ACTION_ADJUST,
            entity_table="khata_adjustments", entity_id=adjustment.id,
            after_value={
                "party_type": party_type, "party_id": str(party_id),
                "adjustment_type": adjustment_type, "amount": str(amount),
            },
            reason=reason,
        )
    return adjustment


def reverse_adjustment(*, adjustment, reason="", user=None):
    """
    Never edits/deletes the original row (Section 10, 26) — marks it
    reversed and creates a brand-new KhataAdjustment of the opposite
    type pointing back at it via `reverses`, so the statement view's
    chronological walk picks up both rows naturally.
    """
    if adjustment.is_reversed:
        raise ValidationError({"status": "This adjustment has already been reversed."})

    if adjustment.adjustment_type in (KhataAdjustment.CREDIT_ADJUSTMENT, KhataAdjustment.DEBIT_ADJUSTMENT):
        # Swapping CREDIT<->DEBIT flips _adjustment_increases_balance's
        # result regardless of party_type, since both branches invert
        # together — see the helper's definition above.
        opposite = (
            KhataAdjustment.DEBIT_ADJUSTMENT
            if adjustment.adjustment_type == KhataAdjustment.CREDIT_ADJUSTMENT
            else KhataAdjustment.CREDIT_ADJUSTMENT
        )
    else:
        # OPENING_BALANCE / CORRECTION always evaluate as "increases the
        # balance" (see the helper) — cancelling that requires picking
        # whichever of CREDIT_ADJUSTMENT/DEBIT_ADJUSTMENT evaluates to
        # "decreases the balance" for THIS party's direction.
        opposite = (
            KhataAdjustment.CREDIT_ADJUSTMENT
            if adjustment.party_type in _RECEIVABLE_STYLE
            else KhataAdjustment.DEBIT_ADJUSTMENT
        )

    with transaction.atomic():
        number = _next_sequence_number(
            KhataAdjustment,
            adjustment.organization_id,
            get_setting_value(adjustment.organization_id, "khata.adjustment_numbering_prefix", default="ADJ"),
            field="adjustment_number",
        )
        reversal = KhataAdjustment.objects.create(
            organization=adjustment.organization,
            adjustment_number=number,
            party_type=adjustment.party_type,
            party_id=adjustment.party_id,
            party_display_name=adjustment.party_display_name,
            adjustment_type=opposite,
            amount=adjustment.amount,
            adjustment_date=timezone.localdate(),
            reason=f"Reversal of {adjustment.adjustment_number}: {reason}",
            reference=adjustment.adjustment_number,
            created_by=user,
            reverses=adjustment,
        )
        adjustment.is_reversed = True
        adjustment.reversed_by = user
        adjustment.reversed_at = timezone.now()
        adjustment.reversal_reason = reason
        adjustment.save(update_fields=["is_reversed", "reversed_by", "reversed_at", "reversal_reason", "updated_at"])
        _write_audit(
            organization=adjustment.organization, actor=user, action_type=AuditLog.ACTION_ADJUST,
            entity_table="khata_adjustments", entity_id=adjustment.id,
            after_value={"is_reversed": True, "reversal_id": str(reversal.id)}, reason=reason,
        )
    return reversal


# ---------------------------------------------------------------------------
# Loans (Sections 11-18)
# ---------------------------------------------------------------------------

def disburse_loan(
    *, organization, direction, counterparty_name, principal_amount, loan_date=None,
    due_date=None, counterparty_type=Loan.INDIVIDUAL, counterparty_phone="",
    counterparty_address="", interest_type=Loan.NONE, interest_value=ZERO,
    purpose="", reference="", notes="", user=None,
):
    principal_amount = Decimal(principal_amount)
    if principal_amount <= 0:
        raise ValidationError({"principal_amount": "Loan amount must be greater than zero."})
    if not counterparty_name:
        raise ValidationError({"counterparty_name": "Borrower/lender name is required."})

    with transaction.atomic():
        number = _next_sequence_number(
            Loan,
            organization.id,
            get_setting_value(organization, "khata.loan_numbering_prefix", default="LN"),
            field="loan_number",
        )
        loan = Loan.objects.create(
            organization=organization,
            loan_number=number,
            direction=direction,
            counterparty_name=counterparty_name,
            counterparty_type=counterparty_type,
            counterparty_phone=counterparty_phone,
            counterparty_address=counterparty_address,
            principal_amount=principal_amount,
            loan_date=loan_date or timezone.localdate(),
            due_date=due_date,
            interest_type=interest_type,
            interest_value=Decimal(interest_value or ZERO),
            purpose=purpose,
            reference=reference,
            notes=notes,
            created_by=user,
        )
        _write_audit(
            organization=organization, actor=user, action_type=AuditLog.ACTION_CREATE,
            entity_table="khata_loans", entity_id=loan.id,
            after_value={"direction": direction, "principal_amount": str(principal_amount), "counterparty_name": counterparty_name},
        )
    return loan


def _recompute_loan_status(loan):
    if loan.status == Loan.CANCELLED:
        return loan
    outstanding = loan.outstanding_amount
    if outstanding <= 0:
        loan.status = Loan.FULLY_REPAID
    elif loan.total_repaid > 0:
        loan.status = Loan.PARTIALLY_REPAID
    elif loan.due_date and loan.due_date < timezone.localdate():
        loan.status = Loan.OVERDUE
    else:
        loan.status = Loan.ACTIVE
    loan.save(update_fields=["status", "updated_at"])
    return loan


def record_loan_repayment(*, loan, amount, payment_method, payment_date=None, reference="", notes="", user=None):
    if loan.status == Loan.CANCELLED:
        raise ValidationError({"loan": "Cannot record a repayment against a cancelled loan."})
    amount = Decimal(amount)
    if amount <= 0:
        raise ValidationError({"amount": "Repayment amount must be greater than zero."})

    with transaction.atomic():
        # select_for_update so two concurrent repayments can't both pass
        # the over-repayment check against a stale outstanding figure
        # (Section 31: prevent repayment greater than outstanding loan).
        locked_loan = Loan.objects.select_for_update().get(pk=loan.pk)
        if amount > locked_loan.outstanding_amount:
            raise ValidationError({
                "amount": f"Repayment (Rs {amount}) exceeds the outstanding loan balance "
                          f"(Rs {locked_loan.outstanding_amount})."
            })
        repayment = LoanRepayment.objects.create(
            organization=locked_loan.organization,
            loan=locked_loan,
            amount=amount,
            payment_method=payment_method,
            payment_date=payment_date or timezone.localdate(),
            reference=reference,
            notes=notes,
            recorded_by=user,
        )
        _recompute_loan_status(locked_loan)
        _write_audit(
            organization=locked_loan.organization, actor=user, action_type=AuditLog.ACTION_CREATE,
            entity_table="khata_loan_repayments", entity_id=repayment.id,
            after_value={"loan": str(locked_loan.id), "amount": str(amount)},
        )
    return repayment


def cancel_loan_repayment(*, repayment, reason="", user=None):
    if repayment.is_cancelled:
        raise ValidationError({"status": "This repayment is already cancelled."})
    with transaction.atomic():
        repayment.is_cancelled = True
        repayment.cancelled_by = user
        repayment.cancelled_at = timezone.now()
        repayment.cancel_reason = reason
        repayment.save(update_fields=["is_cancelled", "cancelled_by", "cancelled_at", "cancel_reason", "updated_at"])
        _recompute_loan_status(repayment.loan)
        _write_audit(
            organization=repayment.organization, actor=user, action_type=AuditLog.ACTION_CANCEL,
            entity_table="khata_loan_repayments", entity_id=repayment.id,
            after_value={"is_cancelled": True}, reason=reason,
        )
    return repayment


def cancel_loan(*, loan, reason="", user=None):
    if loan.status == Loan.CANCELLED:
        raise ValidationError({"status": "This loan is already cancelled."})
    if loan.total_repaid > 0:
        raise ValidationError({"status": "A loan with recorded repayments cannot be cancelled — settle or reverse the repayments first."})
    with transaction.atomic():
        loan.status = Loan.CANCELLED
        loan.cancelled_by = user
        loan.cancelled_at = timezone.now()
        loan.cancel_reason = reason
        loan.save(update_fields=["status", "cancelled_by", "cancelled_at", "cancel_reason", "updated_at"])
        _write_audit(
            organization=loan.organization, actor=user, action_type=AuditLog.ACTION_CANCEL,
            entity_table="khata_loans", entity_id=loan.id,
            after_value={"status": Loan.CANCELLED}, reason=reason,
        )
    return loan


def get_loan_statement(loan):
    rows = [{
        "date": loan.loan_date,
        "type": "Loan Given" if loan.direction == Loan.LEND else "Loan Taken",
        "reference": loan.loan_number,
        "description": loan.purpose or ("Loan disbursed" if loan.direction == Loan.LEND else "Loan received"),
        "amount": loan.principal_amount,
        "source": "loan",
        "source_id": loan.id,
    }]
    if loan.total_interest_amount > 0:
        rows.append({
            "date": loan.loan_date,
            "type": "Interest",
            "reference": loan.loan_number,
            "description": f"{loan.get_interest_type_display()}",
            "amount": loan.total_interest_amount,
            "source": "loan_interest",
            "source_id": loan.id,
        })
    for r in loan.repayments.filter(is_cancelled=False).order_by("payment_date", "created_at"):
        rows.append({
            "date": r.payment_date,
            "type": "Repayment",
            "reference": r.reference or "",
            "description": f"{r.get_payment_method_display()} repayment",
            "amount": -r.amount,
            "source": "loan_repayment",
            "source_id": r.id,
        })
    rows.sort(key=lambda r: r["date"])
    running = ZERO
    for r in rows:
        running += r["amount"]
        r["running_balance"] = running
    return {
        "loan_number": loan.loan_number,
        "counterparty_name": loan.counterparty_name,
        "direction": loan.direction,
        "principal_amount": loan.principal_amount,
        "total_repayable": loan.total_repayable,
        "total_repaid": loan.total_repaid,
        "outstanding_amount": loan.outstanding_amount,
        "status": loan.status,
        "rows": rows,
    }


# ---------------------------------------------------------------------------
# Customer / Supplier Khata (Section 4, 5) — READ ONLY, built from the
# existing apps.sales / apps.purchases data. Nothing here writes a Sale
# or Purchase row.
# ---------------------------------------------------------------------------

def get_customer_statement(customer, date_from=None, date_to=None):
    from apps.customers.serializers import _signed_opening_balance
    from apps.sales.models import SalesOrder, SalesPayment, SalesReturn

    rows = []
    opening = _signed_opening_balance(customer)
    if opening != 0:
        rows.append({
            "date": customer.created_at.date(), "type": "Opening Balance",
            "reference": "", "description": "Opening balance",
            "debit": opening if opening > 0 else ZERO,
            "credit": -opening if opening < 0 else ZERO,
            "source": "opening_balance", "source_id": customer.id,
        })

    sales = SalesOrder.objects.filter(customer=customer).exclude(status__in=[SalesOrder.DRAFT, SalesOrder.CANCELLED])
    if date_from:
        sales = sales.filter(sale_date__gte=date_from)
    if date_to:
        sales = sales.filter(sale_date__lte=date_to)
    for s in sales:
        rows.append({
            "date": s.sale_date, "type": "Sale", "reference": s.sale_number,
            "description": f"Sale #{s.sale_number}", "debit": s.grand_total, "credit": ZERO,
            "source": "sales_order", "source_id": s.id,
        })

    payments = SalesPayment.objects.filter(sale__customer=customer, is_cancelled=False, is_refund=False)
    if date_from:
        payments = payments.filter(payment_date__gte=date_from)
    if date_to:
        payments = payments.filter(payment_date__lte=date_to)
    for p in payments:
        rows.append({
            "date": p.payment_date, "type": "Payment Received", "reference": p.sale.sale_number,
            "description": f"Payment for {p.sale.sale_number}", "debit": ZERO, "credit": p.amount,
            "source": "sales_payment", "source_id": p.id,
        })

    refunds = SalesPayment.objects.filter(sale__customer=customer, is_cancelled=False, is_refund=True)
    if date_from:
        refunds = refunds.filter(payment_date__gte=date_from)
    if date_to:
        refunds = refunds.filter(payment_date__lte=date_to)
    for p in refunds:
        rows.append({
            "date": p.payment_date, "type": "Refund", "reference": p.sale.sale_number,
            "description": f"Refund for {p.sale.sale_number}", "debit": p.amount, "credit": ZERO,
            "source": "sales_refund", "source_id": p.id,
        })

    returns = SalesReturn.objects.filter(customer=customer, status=SalesReturn.PROCESSED)
    if date_from:
        returns = returns.filter(return_date__gte=date_from)
    if date_to:
        returns = returns.filter(return_date__lte=date_to)
    for r in returns:
        return_value = sum((ri.quantity_returned * (ri.sales_item.line_total / ri.sales_item.quantity_ordered)
                             for ri in r.items.all() if ri.sales_item.quantity_ordered), ZERO)
        rows.append({
            "date": r.return_date, "type": "Sales Return", "reference": r.return_number,
            "description": f"Return against {r.sale.sale_number}", "debit": ZERO, "credit": return_value,
            "source": "sales_return", "source_id": r.id,
        })

    adjustments = KhataAdjustment.objects.filter(
        # See the is_reversed note in get_employee_outstanding above — a
        # reversed adjustment stays in the statement; its effect is
        # cancelled by the reversal row, not by hiding this one.
        organization=customer.organization, party_type=PartyType.CUSTOMER, party_id=customer.id,
    )
    if date_from:
        adjustments = adjustments.filter(adjustment_date__gte=date_from)
    if date_to:
        adjustments = adjustments.filter(adjustment_date__lte=date_to)
    for a in adjustments:
        is_debit = _adjustment_increases_balance(a.adjustment_type, PartyType.CUSTOMER)
        rows.append({
            "date": a.adjustment_date, "type": a.get_adjustment_type_display(), "reference": a.adjustment_number,
            "description": a.reason, "debit": a.amount if is_debit else ZERO,
            "credit": ZERO if is_debit else a.amount, "source": "khata_adjustment", "source_id": a.id,
        })

    rows.sort(key=lambda r: r["date"])
    running = ZERO
    for r in rows:
        running += r["debit"] - r["credit"]
        r["balance"] = running

    return {
        "customer_id": customer.id, "customer_name": customer.name,
        "rows": rows, "closing_balance": running,
        "closing_balance_label": "Receivable" if running > 0 else ("Customer Credit" if running < 0 else "Settled"),
    }


def get_supplier_statement(supplier, date_from=None, date_to=None):
    from apps.purchases.models import PurchaseOrder, PurchasePayment, PurchaseReturn

    rows = []
    opening = supplier.opening_balance
    if opening:
        rows.append({
            "date": supplier.created_at.date(), "type": "Opening Balance",
            "reference": "", "description": "Opening balance",
            "debit": ZERO, "credit": opening, "source": "opening_balance", "source_id": supplier.id,
        })

    # DRAFT/CANCELLED purchases haven't recognized a payable yet (mirrors
    # apps.purchases.services._recognize_payable, which only fires at
    # first goods receipt) — excluded the same way DRAFT/CANCELLED sales
    # are excluded from the customer statement above.
    purchases = PurchaseOrder.objects.filter(supplier=supplier).exclude(
        status__in=[PurchaseOrder.DRAFT, PurchaseOrder.CANCELLED]
    )
    if date_from:
        purchases = purchases.filter(order_date__gte=date_from)
    if date_to:
        purchases = purchases.filter(order_date__lte=date_to)
    for p in purchases:
        rows.append({
            "date": p.order_date, "type": "Purchase", "reference": p.purchase_number,
            "description": f"Purchase #{p.purchase_number}",
            "debit": ZERO, "credit": p.grand_total, "source": "purchase_order", "source_id": p.id,
        })

    payments = PurchasePayment.objects.filter(purchase__supplier=supplier)
    if date_from:
        payments = payments.filter(payment_date__gte=date_from)
    if date_to:
        payments = payments.filter(payment_date__lte=date_to)
    for p in payments:
        rows.append({
            "date": p.payment_date, "type": "Payment to Supplier", "reference": p.purchase.purchase_number,
            "description": f"Payment for {p.purchase.purchase_number}",
            "debit": p.amount, "credit": ZERO, "source": "purchase_payment", "source_id": p.id,
        })

    returns = PurchaseReturn.objects.filter(supplier=supplier, status=PurchaseReturn.PROCESSED)
    if date_from:
        returns = returns.filter(return_date__gte=date_from)
    if date_to:
        returns = returns.filter(return_date__lte=date_to)
    for r in returns:
        rows.append({
            "date": r.return_date, "type": "Purchase Return", "reference": r.return_number,
            "description": f"Return against {r.purchase.purchase_number}",
            "debit": r.total_return_amount, "credit": ZERO, "source": "purchase_return", "source_id": r.id,
        })

    adjustments = KhataAdjustment.objects.filter(
        # See the is_reversed note in get_employee_outstanding above.
        organization=supplier.organization, party_type=PartyType.SUPPLIER, party_id=supplier.id,
    )
    if date_from:
        adjustments = adjustments.filter(adjustment_date__gte=date_from)
    if date_to:
        adjustments = adjustments.filter(adjustment_date__lte=date_to)
    for a in adjustments:
        is_credit = _adjustment_increases_balance(a.adjustment_type, PartyType.SUPPLIER)
        rows.append({
            "date": a.adjustment_date, "type": a.get_adjustment_type_display(), "reference": a.adjustment_number,
            "description": a.reason, "debit": ZERO if is_credit else a.amount,
            "credit": a.amount if is_credit else ZERO, "source": "khata_adjustment", "source_id": a.id,
        })

    rows.sort(key=lambda r: r["date"])
    running = ZERO
    for r in rows:
        running += r["credit"] - r["debit"]
        r["balance"] = running

    return {
        "supplier_id": supplier.id, "supplier_name": supplier.company_name,
        "rows": rows, "closing_balance": running,
        "closing_balance_label": "Payable" if running > 0 else ("Supplier Credit / Refund Due" if running < 0 else "Settled"),
    }


# ---------------------------------------------------------------------------
# Dashboard aggregation (Section 3, 15) — real DB data only.
# ---------------------------------------------------------------------------

def get_khata_dashboard_summary(organization):
    from apps.customers.models import Customer
    from apps.customers.serializers import _current_balance
    from apps.suppliers.models import Supplier

    today = timezone.localdate()
    month_start = today.replace(day=1)

    customer_receivable = ZERO
    for c in Customer.objects.filter(organization=organization, is_deleted=False):
        balance = _current_balance(c)
        if balance > 0:
            customer_receivable += balance

    supplier_payable = ZERO
    for s in Supplier.objects.filter(organization=organization, is_deleted=False):
        if s.current_balance > 0:
            supplier_payable += s.current_balance

    from apps.employees.models import Employee

    employee_outstanding = Employee.objects.filter(
        organization=organization, is_deleted=False, current_balance__gt=0
    ).aggregate(t=Sum("current_balance"))["t"] or ZERO

    loans = Loan.objects.filter(organization=organization).exclude(status=Loan.CANCELLED)
    money_lent = loans.filter(direction=Loan.LEND).aggregate(t=Sum("principal_amount"))["t"] or ZERO
    money_borrowed = loans.filter(direction=Loan.BORROW).aggregate(t=Sum("principal_amount"))["t"] or ZERO
    loan_receivable = sum((l.outstanding_amount for l in loans.filter(direction=Loan.LEND)), ZERO)
    loan_payable = sum((l.outstanding_amount for l in loans.filter(direction=Loan.BORROW)), ZERO)

    from apps.sales.models import SalesPayment
    from apps.purchases.models import PurchasePayment

    from apps.employees.models import EmployeeLedgerEntry

    # Only entry types where cash genuinely left the business count toward
    # "money paid" — FINE/DEDUCTION are DEBIT-direction balance
    # corrections (they reduce what's owed) but no cash actually moves,
    # so counting them here would overstate real cash outflow.
    _employee_cash_out_types = [
        EmployeeLedgerEntry.SALARY_PAYMENT, EmployeeLedgerEntry.ADVANCE, EmployeeLedgerEntry.OTHER_PAYMENT,
    ]

    today_received = (
        SalesPayment.objects.filter(sale__organization=organization, payment_date=today, is_cancelled=False, is_refund=False)
        .aggregate(t=Sum("amount"))["t"] or ZERO
    ) + (
        KhataPayment.objects.filter(organization=organization, payment_date=today, is_cancelled=False, direction=KhataPayment.RECEIVED)
        .aggregate(t=Sum("amount"))["t"] or ZERO
    )
    today_paid = (
        PurchasePayment.objects.filter(purchase__organization=organization, payment_date=today)
        .aggregate(t=Sum("amount"))["t"] or ZERO
    ) + (
        KhataPayment.objects.filter(organization=organization, payment_date=today, is_cancelled=False, direction=KhataPayment.PAID)
        .aggregate(t=Sum("amount"))["t"] or ZERO
    ) + (
        EmployeeLedgerEntry.objects.filter(
            organization=organization, transaction_date=today, is_cancelled=False,
            entry_type__in=_employee_cash_out_types,
        ).aggregate(t=Sum("amount"))["t"] or ZERO
    )

    month_received = (
        SalesPayment.objects.filter(sale__organization=organization, payment_date__gte=month_start, is_cancelled=False, is_refund=False)
        .aggregate(t=Sum("amount"))["t"] or ZERO
    ) + (
        KhataPayment.objects.filter(organization=organization, payment_date__gte=month_start, is_cancelled=False, direction=KhataPayment.RECEIVED)
        .aggregate(t=Sum("amount"))["t"] or ZERO
    )
    month_paid = (
        PurchasePayment.objects.filter(purchase__organization=organization, payment_date__gte=month_start)
        .aggregate(t=Sum("amount"))["t"] or ZERO
    ) + (
        KhataPayment.objects.filter(organization=organization, payment_date__gte=month_start, is_cancelled=False, direction=KhataPayment.PAID)
        .aggregate(t=Sum("amount"))["t"] or ZERO
    ) + (
        EmployeeLedgerEntry.objects.filter(
            organization=organization, transaction_date__gte=month_start, is_cancelled=False,
            entry_type__in=_employee_cash_out_types,
        ).aggregate(t=Sum("amount"))["t"] or ZERO
    )

    return {
        "customer_receivable": customer_receivable,
        "supplier_payable": supplier_payable,
        "employee_outstanding": employee_outstanding,
        "money_lent": money_lent,
        "money_borrowed": money_borrowed,
        "loan_receivable": loan_receivable,
        "loan_payable": loan_payable,
        "today_received": today_received,
        "today_paid": today_paid,
        "month_received": month_received,
        "month_paid": month_paid,
        "outstanding_receivables": customer_receivable + loan_receivable,
        "outstanding_payables": supplier_payable + loan_payable + employee_outstanding,
    }


def get_loan_dashboard_summary(organization):
    loans = Loan.objects.filter(organization=organization).exclude(status=Loan.CANCELLED)
    lend = loans.filter(direction=Loan.LEND)
    borrow = loans.filter(direction=Loan.BORROW)
    return {
        "total_money_lent": lend.aggregate(t=Sum("principal_amount"))["t"] or ZERO,
        "total_loan_receivable": sum((l.outstanding_amount for l in lend), ZERO),
        "total_repaid_to_us": sum((l.total_repaid for l in lend), ZERO),
        "total_money_borrowed": borrow.aggregate(t=Sum("principal_amount"))["t"] or ZERO,
        "total_loan_payable": sum((l.outstanding_amount for l in borrow), ZERO),
        "total_repaid_by_us": sum((l.total_repaid for l in borrow), ZERO),
        "active_loans": loans.filter(status__in=[Loan.ACTIVE, Loan.PARTIALLY_REPAID]).count(),
        "overdue_loans": loans.filter(status=Loan.OVERDUE).count(),
    }


def get_aging_buckets(outstanding_items):
    """
    outstanding_items: iterable of (due_date_or_reference_date, amount).
    Buckets by days-past-due against today — kept deliberately simple
    (Section 22): current / 1-30 / 31-60 / 61-90 / 90+.
    """
    today = timezone.localdate()
    buckets = {"current": ZERO, "1_30": ZERO, "31_60": ZERO, "61_90": ZERO, "90_plus": ZERO}
    for ref_date, amount in outstanding_items:
        if not ref_date or ref_date >= today:
            buckets["current"] += amount
            continue
        days = (today - ref_date).days
        if days <= 30:
            buckets["1_30"] += amount
        elif days <= 60:
            buckets["31_60"] += amount
        elif days <= 90:
            buckets["61_90"] += amount
        else:
            buckets["90_plus"] += amount
    return buckets
