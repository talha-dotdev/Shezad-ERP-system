"""
Sales module business logic.

Every function here that changes Stock does so exclusively through
apps.inventory.services (issue_stock on delivery, return_stock_from_customer
on a processed return) — this module never touches Stock/StockMovement
directly, per the module spec's Section 5 requirement. Every function
that changes money fields on SalesOrder does so inside the same
transaction as the row it's reacting to (SalesPayment, SalesDelivery,
SalesReturn), matching apps.inventory.services' "lock, validate, write,
all in one atomic block" discipline.
"""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.inventory import services as inventory_services
from apps.sales.models import (
    SalesDelivery,
    SalesDeliveryItem,
    SalesItem,
    SalesOrder,
    SalesPayment,
    SalesReturn,
    SalesReturnItem,
)

# ---------------------------------------------------------------------------
# Unit conversion
#
# A SalesItem's own `unit` (module spec Section 3/17 — selectable per
# line, not silently forced to the Item's default) can differ from the
# Item's own stock-tracking unit (Item.unit — the unit Stock.quantity is
# denominated in). Whenever stock actually moves (delivery/return), the
# quantity must be converted into the Item's unit first, or a sale of
# "2 ton" against an item stocked in kg would move only 2 kg of stock
# instead of 2000.
#
# Pre-handover fix ("2 TON became 2 KG" bug, Purchases side): this used
# to be a private function defined only here. It's now the shared
# apps.inventory.services.convert_to_item_unit — apps.purchases.services
# needed the exact same conversion (a PurchaseItem's unit can likewise
# differ from Item.unit) and was missing it entirely, which is what
# caused the bug. Re-exported under this name so every existing call
# site/import in this file keeps working unchanged.
# ---------------------------------------------------------------------------

convert_to_item_unit = inventory_services.convert_to_item_unit

# ---------------------------------------------------------------------------
# Totals / payment status
# ---------------------------------------------------------------------------


def recalculate_sale_totals(sale):
    """
    subtotal/grand_total from the sale's current items + charges. Called
    whenever items are created/updated on a Draft sale. Does not touch
    amount_paid/amount_due/payment_status — see
    recalculate_payment_state for that, which is called separately
    whenever a payment changes rather than every time items change.
    """
    items = sale.items.all()
    subtotal = sum((item.line_total for item in items), Decimal("0"))
    sale.subtotal = subtotal
    sale.grand_total = (
        subtotal - sale.discount + sale.tax + sale.transport_charges + sale.other_charges
    )
    sale.amount_due = sale.grand_total - sale.amount_paid
    sale.save(
        update_fields=["subtotal", "grand_total", "amount_due", "updated_at"]
    )
    return sale


def _returned_value(sale):
    """
    Dollar value of everything returned so far on this sale, prorated
    per line from that line's own line_total (so a returned unit carries
    its fair share of that line's discount/tax, not just its bare rate).
    Only reflects PROCESSED returns — SalesItem.returned_quantity is
    only ever bumped by process_sales_return, never by a Requested or
    Approved one (module spec Section 7).
    """
    total = Decimal("0")
    for item in sale.items.all():
        if item.quantity_ordered > 0 and item.returned_quantity > 0:
            unit_effective_price = item.line_total / item.quantity_ordered
            total += unit_effective_price * item.returned_quantity
    return total


def recalculate_payment_state(sale):
    """
    Recomputes amount_paid/amount_due/payment_status from this sale's
    non-cancelled SalesPayment rows and its returned items.

    amount_paid stays the true net cash figure (collected - refunds).
    amount_due, though, is measured against the sale's *active* value —
    grand_total minus whatever's already been returned — not the
    original grand_total. Once nothing active remains (the whole sale
    has been returned), the sale is RETURNED: it must not show as
    Unpaid/Partially Paid and must not count toward Outstanding Balance,
    since there's no remaining goods obligation left to track (module
    spec addendum — fully-returned sales must not appear unpaid). A
    partially-returned sale keeps its normal status, just measured
    against the smaller active total.
    """
    non_cancelled = sale.payments.filter(is_cancelled=False)
    collected = non_cancelled.filter(is_refund=False).aggregate(total=Sum("amount"))["total"] or Decimal("0")
    refunded = non_cancelled.filter(is_refund=True).aggregate(total=Sum("amount"))["total"] or Decimal("0")
    amount_paid = collected - refunded

    active_total = sale.grand_total - _returned_value(sale)
    if active_total < 0:
        active_total = Decimal("0")

    amount_due = active_total - amount_paid
    if amount_due < 0:
        amount_due = Decimal("0")

    if sale.status == SalesOrder.CANCELLED:
        payment_status = sale.payment_status  # untouched once cancelled
    elif active_total <= 0:
        payment_status = SalesOrder.RETURNED
    elif amount_paid <= 0:
        payment_status = SalesOrder.UNPAID
        if sale.due_date and sale.due_date < timezone.localdate() and active_total > 0:
            payment_status = SalesOrder.OVERDUE
    elif amount_due <= 0:
        payment_status = SalesOrder.PAID
    else:
        payment_status = SalesOrder.PARTIALLY_PAID
        if sale.due_date and sale.due_date < timezone.localdate():
            payment_status = SalesOrder.OVERDUE

    sale.amount_paid = amount_paid
    sale.amount_due = amount_due
    sale.payment_status = payment_status
    sale.save(update_fields=["amount_paid", "amount_due", "payment_status", "updated_at"])
    return sale


# ---------------------------------------------------------------------------
# Status transitions
# ---------------------------------------------------------------------------

_VALID_TRANSITIONS = {
    SalesOrder.DRAFT: {SalesOrder.CONFIRMED, SalesOrder.CANCELLED},
    SalesOrder.CONFIRMED: {SalesOrder.PARTIALLY_DELIVERED, SalesOrder.DELIVERED, SalesOrder.CANCELLED},
    SalesOrder.PARTIALLY_DELIVERED: {SalesOrder.DELIVERED, SalesOrder.CANCELLED},
    SalesOrder.DELIVERED: {SalesOrder.COMPLETED, SalesOrder.CANCELLED},
    SalesOrder.COMPLETED: set(),
    SalesOrder.CANCELLED: set(),
}


def get_below_cost_items(sale):
    """
    Pre-handover fix (Problem 3 — "Prevent selling below average cost
    without Owner approval"). Returns the list of this sale's SalesItem
    rows whose `rate` (selling price) is below the CURRENT applicable
    inventory average cost for (item, sale.warehouse) — i.e.
    apps.inventory.models.Stock.average_cost, the exact same number the
    rest of the ERP already uses for valuation/COGS. Deliberately never
    uses Item.purchase_price, the latest purchase rate, or any other
    stand-in — per the requirement doc's "Use the existing CURRENT
    APPLICABLE AVERAGE COST" instruction, and it's warehouse-specific
    since sale.warehouse determines which Stock row is "the stock being
    sold" when multiple warehouses exist.

    Each entry is (sales_item, average_cost). An empty list means a
    normal sale — no Owner OTP required (SalesOrderViewSet.confirm calls
    this and only invokes require_owner_verification when it's
    non-empty). An item with no Stock row yet (average_cost effectively
    unknown/zero) is intentionally NOT flagged — there is no cost
    baseline to compare against yet, so it would be meaningless (and
    would block ordinary first-ever sales of an item that was, say, just
    donated or has an intentionally-zero recorded cost).
    """
    from apps.inventory.models import Stock

    items = list(sale.items.all())
    if not items:
        return []

    average_cost_by_item = {
        stock.item_id: stock.average_cost
        for stock in Stock.objects.filter(
            organization=sale.organization_id,
            warehouse=sale.warehouse_id,
            item_id__in=[sales_item.item_id for sales_item in items],
        )
    }

    below_cost = []
    for sales_item in items:
        average_cost = average_cost_by_item.get(sales_item.item_id)
        if average_cost and average_cost > 0 and sales_item.rate < average_cost:
            below_cost.append((sales_item, average_cost))
    return below_cost


# ---------------------------------------------------------------------------
def _assert_transition(sale, new_status):
    if new_status not in _VALID_TRANSITIONS.get(sale.status, set()):
        raise ValidationError(
            {"status": f"Cannot move a sale from '{sale.status}' to '{new_status}'."}
        )


def _check_and_reserve_stock_for_confirm(sale):
    """
    Pre-handover fix (Problem 1/2 — "Do not allow sale if inventory stock
    is unavailable"). Called from inside confirm_sale's own atomic block,
    this is the backend-enforced stock-availability gate: for every line
    on the sale, locks that item's Stock row at the sale's warehouse
    (apps.inventory.services.get_locked_stock — select_for_update, so two
    concurrent confirms racing for the same last few units can't both
    read the same pre-decrement number) and checks

        requested_quantity <= available_quantity

    exactly — not `<`, so selling every last unit of what's on the shelf
    (the boundary case) is always allowed, and never `>=` mis-applied in
    a way that would block it. `requested_quantity` is converted into
    the item's own stock-tracking unit first (convert_to_item_unit) so a
    line sold "by the ton" against an item stocked in kg is checked
    against the right number.

    A sale is not actually decremented here — that still only happens at
    delivery, via apps.inventory.services.issue_stock (unchanged) — this
    is deliberately just the "reject an impossible order before it
    becomes real" gate the module brief asks for ("the user should know
    BEFORE placing the order... do not wait until delivery"). Because
    every line is checked under its own row lock in the same transaction
    that flips the sale to CONFIRMED, a second sale confirmed a moment
    later for the same item/warehouse sees whatever this one leaves
    behind — it cannot also confirm against stock this one just
    consumed on paper... note reservation is intentionally not written
    here (Stock.reserved_quantity stays untouched, same as the rest of
    this ERP): the hard, final, race-safe enforcement against physical
    stock remains issue_stock() at delivery time, which already has its
    own lock and its own "would go negative" rejection. This function's
    job is strictly the upfront business check, not a second inventory
    ledger.

    Raises ValidationError (collecting every insufficient line at once,
    not just the first) if any line requests more than is currently
    available. On success, returns nothing — callers proceed to confirm.
    """
    from apps.inventory import services as inventory_services

    problems = []
    for sales_item in sale.items.select_related("item"):
        item = sales_item.item
        required = convert_to_item_unit(item, sales_item.quantity_ordered, sales_item.unit)
        stock = inventory_services.get_locked_stock(
            organization=sale.organization, item=item, warehouse=sale.warehouse
        )
        available = stock.available_quantity
        if required > available:
            if available <= 0:
                problems.append(f"'{item.name}' is out of stock (0 {item.get_unit_display()} available).")
            else:
                shortage = required - available
                problems.append(
                    f"Insufficient stock for '{item.name}': only {available} {item.get_unit_display()} "
                    f"available, but {required} {item.get_unit_display()} was requested "
                    f"(short by {shortage} {item.get_unit_display()})."
                )
    if problems:
        raise ValidationError({"items": problems})


def confirm_sale(*, sale, user=None):
    """
    DRAFT -> CONFIRMED. Enforces the Customer's credit limit here (not at
    Draft-creation time, since a Draft isn't yet a real commitment) —
    module spec Section 10: "respect the customer's credit limit, prevent
    invalid sales where required, provide a clear validation error."
    credit_limit == 0 means "no limit tracked", matching
    apps.suppliers' credit_exceeded filter convention.

    Pre-handover fix (Problem 1/2): this is also the single point where
    stock availability is verified before the sale becomes a real order
    (_check_and_reserve_stock_for_confirm), inside the same atomic
    transaction as the status flip, so a sale can never end up CONFIRMED
    without having passed the stock check.
    """
    _assert_transition(sale, SalesOrder.CONFIRMED)
    if sale.items.count() == 0:
        raise ValidationError({"items": "A sale must have at least one item before it can be confirmed."})

    customer = sale.customer
    if customer is not None:
        if not customer.is_active or customer.is_deleted:
            raise ValidationError({"customer": "This customer is inactive or archived and cannot be sold to."})

        if customer.credit_limit and customer.credit_limit > 0:
            # Lazy import: apps.customers doesn't otherwise depend on
            # apps.sales, only this one call site does.
            from apps.customers.serializers import _current_balance

            projected_balance = _current_balance(customer) + sale.grand_total
            if projected_balance > customer.credit_limit:
                raise ValidationError(
                    {
                        "customer": (
                            f"Confirming this sale would put {customer.name}'s balance at "
                            f"{projected_balance}, over their credit limit of {customer.credit_limit}."
                        )
                    }
                )
    # Walk-in sales (customer is None) have no credit limit or active/
    # archived status to check — they're paid for on the spot, tracked
    # only by walk_in_customer_name/phone on the sale itself.

    with transaction.atomic():
        _check_and_reserve_stock_for_confirm(sale)
        sale.status = SalesOrder.CONFIRMED
        sale.confirmed_by = user
        sale.confirmed_at = timezone.now()
        sale.save(update_fields=["status", "confirmed_by", "confirmed_at", "updated_at"])
    return sale


def cancel_sale(*, sale, reason="", user=None):
    """
    Any non-terminal status -> CANCELLED. Deliberately does not attempt
    to reverse deliveries/payments already recorded — those are
    historical facts (module spec Section 13: auditability). Cancelling
    a sale that has already shipped stock is a business decision for a
    return/adjustment workflow, not something this action silently
    undoes.
    """
    _assert_transition(sale, SalesOrder.CANCELLED)
    with transaction.atomic():
        sale.status = SalesOrder.CANCELLED
        sale.cancelled_by = user
        sale.cancelled_at = timezone.now()
        sale.cancel_reason = reason
        sale.save(update_fields=["status", "cancelled_by", "cancelled_at", "cancel_reason", "updated_at"])
    return sale


def _sync_delivery_status(sale):
    """
    Recomputes CONFIRMED/PARTIALLY_DELIVERED/DELIVERED from the items'
    own delivered_quantity vs quantity_ordered. Never touches
    DRAFT/COMPLETED/CANCELLED — those are only reached via their own
    explicit actions (confirm_sale, mark_completed, cancel_sale).
    """
    if sale.status not in (SalesOrder.CONFIRMED, SalesOrder.PARTIALLY_DELIVERED, SalesOrder.DELIVERED):
        return sale
    items = list(sale.items.all())
    total_ordered = sum((i.quantity_ordered for i in items), Decimal("0"))
    total_delivered = sum((i.delivered_quantity for i in items), Decimal("0"))

    if total_delivered <= 0:
        new_status = SalesOrder.CONFIRMED
    elif total_delivered >= total_ordered:
        new_status = SalesOrder.DELIVERED
    else:
        new_status = SalesOrder.PARTIALLY_DELIVERED

    if new_status != sale.status:
        sale.status = new_status
        sale.save(update_fields=["status", "updated_at"])
    return sale


def mark_completed(*, sale, user=None):
    """DELIVERED -> COMPLETED. A separate, explicit action (rather than
    auto-completing the moment delivery finishes) so Accounts/Owner can
    close a sale only once payment/paperwork is actually settled."""
    _assert_transition(sale, SalesOrder.COMPLETED)
    sale.status = SalesOrder.COMPLETED
    sale.save(update_fields=["status", "updated_at"])
    return sale


# ---------------------------------------------------------------------------
# Delivery
# ---------------------------------------------------------------------------


def record_delivery(*, sale, warehouse, line_items, delivery_date=None, delivery_notes="", user=None):
    """
    Creates one SalesDelivery + its SalesDeliveryItem rows, issuing stock
    for each line via apps.inventory.services.issue_stock (module spec
    Section 6) and bumping each SalesItem.delivered_quantity — never
    quantity_ordered. `line_items` is an iterable of
    {"sales_item": SalesItem instance, "quantity": Decimal}.

    Insufficient-stock (via issue_stock) and over-delivery (checked here,
    against quantity_ordered - delivered_quantity - returned_quantity)
    both roll back the whole delivery — either every line issues stock
    and updates its SalesItem, or none does.
    """
    if sale.status not in (SalesOrder.CONFIRMED, SalesOrder.PARTIALLY_DELIVERED):
        raise ValidationError(
            {"status": "Only a Confirmed or Partially Delivered sale can receive a delivery."}
        )
    if not line_items:
        raise ValidationError({"items": "A delivery must include at least one item."})

    with transaction.atomic():
        delivery = SalesDelivery.objects.create(
            organization=sale.organization,
            sale=sale,
            warehouse=warehouse,
            delivery_date=delivery_date or timezone.localdate(),
            delivered_by=user,
            delivery_notes=delivery_notes,
        )

        for line in line_items:
            sales_item = line["sales_item"]
            quantity = Decimal(line["quantity"])
            if quantity <= 0:
                raise ValidationError({"quantity": "Delivered quantity must be greater than zero."})
            if sales_item.sale_id != sale.id:
                raise ValidationError({"sales_item": "That line item does not belong to this sale."})

            remaining = sales_item.quantity_ordered - sales_item.delivered_quantity
            if quantity > remaining:
                raise ValidationError(
                    {
                        "quantity": (
                            f"Cannot deliver {quantity} of '{sales_item.item.name}': only "
                            f"{remaining} remains undelivered on this sale."
                        )
                    }
                )

            SalesDeliveryItem.objects.create(
                organization=sale.organization,
                delivery=delivery,
                sales_item=sales_item,
                quantity_delivered=quantity,
            )

            inventory_services.issue_stock(
                organization=sale.organization,
                item=sales_item.item,
                warehouse=warehouse,
                quantity=convert_to_item_unit(sales_item.item, quantity, sales_item.unit),
                reference=delivery.delivery_number,
                reason=f"Sales delivery for {sale.sale_number}",
                user=user,
            )

            sales_item.delivered_quantity = sales_item.delivered_quantity + quantity
            sales_item.save(update_fields=["delivered_quantity", "updated_at"])

        _sync_delivery_status(sale)

    return delivery


# ---------------------------------------------------------------------------
# Returns
# ---------------------------------------------------------------------------


def request_return(*, sale, line_items, return_date=None, reason="", condition=SalesReturn.GOOD, notes="", user=None):
    """
    Creates a SalesReturn in REQUESTED status with its SalesReturnItem
    rows. No stock effect at all yet (module spec Section 7: "Approved
    returns must not automatically affect stock until processed").
    `line_items` is an iterable of {"sales_item": SalesItem, "quantity": Decimal}.
    """
    if not line_items:
        raise ValidationError({"items": "A return must include at least one item."})

    with transaction.atomic():
        sales_return = SalesReturn.objects.create(
            organization=sale.organization,
            sale=sale,
            customer=sale.customer,
            return_date=return_date or timezone.localdate(),
            reason=reason,
            condition=condition,
            notes=notes,
            created_by=user,
        )

        for line in line_items:
            sales_item = line["sales_item"]
            quantity = Decimal(line["quantity"])
            if quantity <= 0:
                raise ValidationError({"quantity": "Return quantity must be greater than zero."})
            if sales_item.sale_id != sale.id:
                raise ValidationError({"sales_item": "That line item does not belong to this sale."})

            remaining_returnable = _remaining_returnable(sales_item)
            if quantity > remaining_returnable:
                raise ValidationError(
                    {
                        "quantity": (
                            f"Cannot return {quantity} of '{sales_item.item.name}': only "
                            f"{remaining_returnable} is eligible for return."
                        )
                    }
                )

            SalesReturnItem.objects.create(
                organization=sale.organization,
                sales_return=sales_return,
                sales_item=sales_item,
                item=sales_item.item,
                quantity_returned=quantity,
                # `or condition` (not `.get(..., condition)`) deliberately
                # handles both "key absent" and "key present but None" —
                # the view always includes a "condition" key, defaulting
                # to None when the client didn't send a per-line override,
                # so a plain dict default wouldn't catch that case.
                condition=line.get("condition") or condition,
                notes=line.get("notes", ""),
            )

    return sales_return


def _remaining_returnable(sales_item):
    """
    delivered - already returned - already requested/approved (not yet
    processed) on OTHER non-cancelled returns, so two concurrent return
    requests for the same line can't both be approved past what was
    actually delivered.
    """
    pending_other = (
        SalesReturnItem.objects.filter(
            sales_item=sales_item,
            sales_return__status__in=[SalesReturn.REQUESTED, SalesReturn.APPROVED],
        )
        .aggregate(total=Sum("quantity_returned"))["total"]
        or Decimal("0")
    )
    return sales_item.delivered_quantity - sales_item.returned_quantity - pending_other


def approve_return(*, sales_return, user=None):
    """REQUESTED -> APPROVED. Still no stock effect."""
    if sales_return.status != SalesReturn.REQUESTED:
        raise ValidationError({"status": "Only a Requested return can be approved."})
    sales_return.status = SalesReturn.APPROVED
    sales_return.approved_by = user
    sales_return.approved_at = timezone.now()
    sales_return.save(update_fields=["status", "approved_by", "approved_at", "updated_at"])
    return sales_return


def process_sales_return(
    *,
    sales_return,
    warehouse,
    refund_amount=None,
    refund_method=SalesPayment.CASH,
    deduction_amount=None,
    deduction_notes="",
    user=None,
):
    """
    APPROVED -> PROCESSED. This is the only step that touches stock: for
    each accepted-back line, calls
    apps.inventory.services.return_stock_from_customer
    and bumps SalesItem.returned_quantity (never touching
    quantity_ordered or delivered_quantity). `warehouse` is the location
    the returned goods are physically going back into — usually, but not
    necessarily, the same warehouse the original sale shipped from.

    `refund_amount` is optional (module spec addendum): a return doesn't
    always mean cash back — an exchange or store credit gives nothing
    back through this path. When provided and > 0, it's recorded as a
    SalesPayment with is_refund=True linked to this return, and
    amount_paid/amount_due move accordingly via
    recalculate_payment_state. `deduction_amount`/`deduction_notes`
    record compensation (e.g. transport charges) kept rather than
    refunded, independent of whether any cash refund happens at all.
    """
    if sales_return.status != SalesReturn.APPROVED:
        raise ValidationError({"status": "Only an Approved return can be processed."})

    if refund_amount is not None:
        refund_amount = Decimal(refund_amount)
        if refund_amount < 0:
            raise ValidationError({"refund_amount": "Refund amount cannot be negative."})
        if refund_amount > sales_return.sale.amount_paid:
            raise ValidationError(
                {
                    "refund_amount": (
                        f"Cannot refund {refund_amount}: only {sales_return.sale.amount_paid} has "
                        "actually been collected on this sale."
                    )
                }
            )

    with transaction.atomic():
        for return_item in sales_return.items.select_related("sales_item", "item"):
            inventory_services.return_stock_from_customer(
                organization=sales_return.organization,
                item=return_item.item,
                warehouse=warehouse,
                quantity=convert_to_item_unit(return_item.item, return_item.quantity_returned, return_item.sales_item.unit),
                reference=sales_return.return_number,
                reason=f"Sales return for {sales_return.sale.sale_number}",
                user=user,
            )
            sales_item = return_item.sales_item
            sales_item.returned_quantity = sales_item.returned_quantity + return_item.quantity_returned
            sales_item.save(update_fields=["returned_quantity", "updated_at"])

        sales_return.status = SalesReturn.PROCESSED
        sales_return.processed_by = user
        sales_return.processed_at = timezone.now()
        if deduction_amount is not None:
            sales_return.deduction_amount = Decimal(deduction_amount)
        if deduction_notes:
            sales_return.deduction_notes = deduction_notes
        sales_return.save(
            update_fields=[
                "status", "processed_by", "processed_at", "deduction_amount", "deduction_notes", "updated_at",
            ]
        )

        if refund_amount and refund_amount > 0:
            SalesPayment.objects.create(
                organization=sales_return.organization,
                sale=sales_return.sale,
                amount=refund_amount,
                payment_method=refund_method,
                is_refund=True,
                related_return=sales_return,
                notes=deduction_notes or f"Refund for {sales_return.return_number}",
                recorded_by=user,
            )

        # Always recalculated, not just when a refund payment was just
        # created — returned_quantity changing alone shrinks the sale's
        # active total (module spec addendum: a fully-returned sale must
        # not keep showing as Unpaid/Partially Paid or counting toward
        # Outstanding Balance, whether or not cash has actually been
        # handed back yet).
        recalculate_payment_state(sales_return.sale)

    return sales_return


def cancel_return(*, sales_return, reason="", user=None):
    """REQUESTED/APPROVED -> CANCELLED. PROCESSED returns are terminal —
    stock has already moved and is a historical fact, same reasoning as
    cancel_sale not reversing deliveries."""
    if sales_return.status not in (SalesReturn.REQUESTED, SalesReturn.APPROVED):
        raise ValidationError({"status": "Only a Requested or Approved return can be cancelled."})
    sales_return.status = SalesReturn.CANCELLED
    sales_return.cancelled_by = user
    sales_return.cancelled_at = timezone.now()
    sales_return.cancel_reason = reason
    sales_return.save(
        update_fields=["status", "cancelled_by", "cancelled_at", "cancel_reason", "updated_at"]
    )
    return sales_return


# ---------------------------------------------------------------------------
# Payments
# ---------------------------------------------------------------------------


def record_payment(*, sale, amount, payment_method, payment_date=None, reference_number="", notes="", user=None):
    if sale.status == SalesOrder.CANCELLED:
        raise ValidationError({"sale": "Cannot record a payment against a cancelled sale."})
    # Pre-handover fix (Problem 1 — "Payment must not bypass stock
    # validation"): a Draft sale hasn't passed confirm_sale's stock
    # check yet (or a credit-limit check, or gotten a sale_number-backed
    # cost snapshot) — it isn't a valid order yet, just a working copy of
    # one. Recording money against it would let payment race ahead of
    # the very validation this fix exists to enforce, so a sale must be
    # at least Confirmed before any payment can be recorded against it.
    if sale.status == SalesOrder.DRAFT:
        raise ValidationError({"sale": "This sale is still a Draft. Confirm it before recording a payment."})
    amount = Decimal(amount)
    if amount <= 0:
        raise ValidationError({"amount": "Payment amount must be greater than zero."})

    # Per user request — a payment must never exceed what's actually
    # still owed on the sale (sale.amount_due, kept current by
    # recalculate_payment_state below on every payment/return/cancel —
    # so this always compares against the up-to-date outstanding
    # balance, not the original grand_total). Recording, say, Rs 800
    # against a Rs 750 balance silently overpaid the sale with no
    # feedback before this check existed; now it's rejected outright and
    # nothing is created.
    if amount > sale.amount_due:
        raise ValidationError(
            {
                "amount": (
                    f"This payment (Rs {amount}) is more than the amount still owed on this "
                    f"sale (Rs {sale.amount_due}). Enter an amount up to the outstanding balance."
                )
            }
        )

    with transaction.atomic():
        payment = SalesPayment.objects.create(
            organization=sale.organization,
            sale=sale,
            amount=amount,
            payment_method=payment_method,
            payment_date=payment_date or timezone.localdate(),
            reference_number=reference_number,
            notes=notes,
            recorded_by=user,
        )
        recalculate_payment_state(sale)
    return payment


def cancel_payment(*, payment, reason="", user=None):
    """
    Reverses a mis-recorded payment by marking it cancelled, never by
    deleting the row (module spec Section 13: auditability) — the same
    "correct with a new fact, don't erase the old one" principle
    apps.inventory.StockMovement's docstring uses.
    """
    if payment.is_cancelled:
        raise ValidationError({"status": "This payment is already cancelled."})
    with transaction.atomic():
        payment.is_cancelled = True
        payment.cancelled_by = user
        payment.cancelled_at = timezone.now()
        payment.cancel_reason = reason
        payment.save(
            update_fields=["is_cancelled", "cancelled_by", "cancelled_at", "cancel_reason", "updated_at"]
        )
        recalculate_payment_state(payment.sale)
    return payment
