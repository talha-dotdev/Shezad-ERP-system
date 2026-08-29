"""
Purchases business logic (Stage 2).

This is the ONLY module allowed to:
  - call apps.inventory.services.receive_stock() / return_stock_to_supplier()
  - write to apps.suppliers.Supplier.current_balance

Views/serializers must call these functions rather than mutating
PurchaseOrder/PurchaseItem/Supplier fields directly — same discipline
apps.inventory.services already established for Stock.

--------------------------------------------------------------------
DESIGN DECISION FLAGGED FOR REVIEW — supplier payable recognition
--------------------------------------------------------------------
The module plan's diagram is: Purchase Order -> Receiving -> Inventory
Stock Movement -> Supplier Payable — payable comes AFTER receiving, not
at PO creation. But receiving can be partial, and a supplier's real
invoice (SupplierBill) is almost always for the FULL order value, not a
per-delivery fraction. Splitting the payable proportionally across
partial receipts (and separately allocating header-level
discount/tax/transport/other charges across those fractions) adds a lot
of fragile fractional-allocation logic for a business scenario
("supplier invoices per partial delivery") this ERP hasn't described.

Decision made here: the FULL grand_total is recognized as payable
(added to Supplier.current_balance) at the FIRST goods receipt against
a purchase order — whether that receipt is partial or full — mirroring
how the supplier's own invoice normally covers the whole order.
Subsequent receipts against the same order cause no further balance
change (already recognized). This is implemented WITHOUT adding a new
field to PurchaseOrder: "first receipt" is detected by checking whether
any COMPLETED GoodsReceipt already exists for this purchase before the
one being created, so Stage 1's schema does not need to change.

If your business actually invoices/pays per partial delivery, this one
function (_recognize_payable, called from create_goods_receipt) is the
only place that
needs to change — nothing else in this file depends on the timing.
--------------------------------------------------------------------
"""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.inventory import services as inventory_services
from apps.inventory.models import Item
from apps.purchases.models import (
    GoodsReceipt,
    GoodsReceiptItem,
    PurchaseItem,
    PurchaseOrder,
    PurchasePayment,
    PurchaseReturn,
    PurchaseReturnItem,
)
from apps.suppliers.models import Supplier


# ---------------------------------------------------------------------------
# Totals
# ---------------------------------------------------------------------------

def recalculate_purchase_totals(purchase):
    """
    Recomputes every PurchaseItem.line_total and the PurchaseOrder header
    totals from current item/charge data. Decimal throughout — no floats.
    Called by the serializer after items are created/updated (and after
    any header field, including transport_charges/other_charges, is
    edited — see PurchaseOrderDetailSerializer.update, which always
    calls this), and is the ONLY place these numbers are computed (never
    trust a client-supplied total, per the module plan's "important
    financial calculations must be validated on the backend" rule).

    Landed-cost allocation (pre-handover fix): also computes each item's
    `allocated_charges` and `landed_unit_cost` here — transport_charges +
    other_charges are allocated across items PROPORTIONAL TO EACH LINE'S
    OWN BASE VALUE (quantity * rate), not raw quantity. Value-based
    allocation is the standard real-world approach for landed
    cost/freight allocation, and it is deliberately used instead of a
    quantity/weight split because a single purchase can mix items with
    different units of measure (kg, pcs, litre, ...) — summing raw
    quantities across units ("10 kg + 5 pcs") is meaningless, while each
    line's own currency value is inherently unit-agnostic. A single-item
    purchase collapses to exactly this feature's worked example (100% of
    the extra charges land on that one item). If every item's base value
    is zero (e.g. a free-sample purchase with rate=0 that still has real
    shipping charges), the charges are split evenly by item count instead
    so they are never silently dropped from inventory valuation.

    The LAST item in the (stable, created_at-ordered) list always
    absorbs whatever rounding remainder is left after the others are
    each rounded to 2dp, so the allocated amounts always sum to EXACTLY
    transport_charges + other_charges — never a cent more or less. This
    is what prevents the charges from being double-counted or
    under-counted (module plan: "must remain consistent").
    """
    items = list(purchase.items.all())

    subtotal = Decimal("0.00")
    discount_amount = Decimal("0.00")
    tax_amount = Decimal("0.00")
    base_value_total = Decimal("0.00")
    for item in items:
        item.line_total = (item.quantity * item.rate) - item.discount_amount + item.tax_amount
        item_base_value = item.quantity * item.rate
        subtotal += item_base_value
        discount_amount += item.discount_amount
        tax_amount += item.tax_amount
        base_value_total += item_base_value

    extra_charges = purchase.transport_charges + purchase.other_charges

    allocated_so_far = Decimal("0.00")
    item_count = len(items)
    for index, item in enumerate(items):
        item_base_value = item.quantity * item.rate
        is_last = index == item_count - 1

        if extra_charges <= 0:
            allocated = Decimal("0.00")
        elif is_last:
            # Absorb the rounding remainder so the total allocated across
            # all items is exact, not "close".
            allocated = (extra_charges - allocated_so_far).quantize(Decimal("0.01"))
        elif base_value_total > 0:
            allocated = (extra_charges * item_base_value / base_value_total).quantize(Decimal("0.01"))
        else:
            # Every item has zero base value — fall back to an even split
            # by count rather than losing the charges entirely.
            allocated = (extra_charges / item_count).quantize(Decimal("0.01"))

        allocated_so_far += allocated
        item.allocated_charges = allocated
        # Pre-handover fix (unit-aware pricing / precision): quantized to
        # 6dp, matching PurchaseItem.landed_unit_cost's new precision —
        # NOT the 2dp used for allocated_charges/line_total above. This
        # is the canonical per-unit cost basis that later feeds
        # Item.purchase_price and Stock.average_cost (via
        # inventory_services.receive_stock); rounding it to whole cents
        # here, before it's even used, is exactly the premature rounding
        # the fix brief calls out ("Do NOT round intermediate allocated
        # charges incorrectly... preserve sufficient Decimal precision
        # first"). allocated_charges itself stays at 2dp deliberately —
        # it's real money recorded against this line, not a derived
        # per-unit rate, and its remainder-absorption above already
        # guarantees it sums exactly to transport_charges + other_charges.
        item.landed_unit_cost = (
            ((item_base_value + allocated) / item.quantity).quantize(Decimal("0.000001"))
            if item.quantity
            else item.rate
        )
        item.save(
            update_fields=["line_total", "allocated_charges", "landed_unit_cost", "updated_at"]
        )

    purchase.subtotal = subtotal
    purchase.discount_amount = discount_amount
    purchase.tax_amount = tax_amount
    purchase.grand_total = (
        subtotal - discount_amount + tax_amount + purchase.transport_charges + purchase.other_charges
    )
    purchase.save(
        update_fields=["subtotal", "discount_amount", "tax_amount", "grand_total", "updated_at"]
    )
    recompute_payment_status(purchase)
    return purchase


def recompute_payment_status(purchase):
    """UNPAID / PARTIALLY_PAID / PAID / OVERDUE from amount_paid vs
    grand_total and due_date. Does not save() by itself when called from
    recalculate_purchase_totals (that function saves once, separately) —
    callers elsewhere must save explicitly."""
    if purchase.amount_paid >= purchase.grand_total and purchase.grand_total > 0:
        status = PurchaseOrder.PAID
    elif purchase.due_date and purchase.due_date < timezone.localdate() and purchase.amount_paid < purchase.grand_total:
        status = PurchaseOrder.OVERDUE
    elif purchase.amount_paid > 0:
        status = PurchaseOrder.PARTIALLY_PAID
    else:
        status = PurchaseOrder.UNPAID
    if status != purchase.payment_status:
        purchase.payment_status = status
        purchase.save(update_fields=["payment_status", "updated_at"])
    return purchase


# ---------------------------------------------------------------------------
# Status transitions
# ---------------------------------------------------------------------------

def change_purchase_status(*, purchase, new_status, user=None, reason=""):
    """
    Validates against PurchaseOrder.ALLOWED_STATUS_TRANSITIONS and
    applies the new status. Cancelling never reverses inventory or
    supplier balance effects that already happened from a prior
    GoodsReceipt/PurchaseReturn — goods physically received (and the
    payable they created) are real regardless of the remaining,
    undelivered portion being cancelled. Cancelling before any receipt
    ever happened has nothing to reverse in the first place.
    """
    allowed = PurchaseOrder.ALLOWED_STATUS_TRANSITIONS.get(purchase.status, set())
    if new_status not in allowed:
        raise ValidationError(
            {"status": f"Cannot move from {purchase.status} to {new_status}."}
        )

    purchase.status = new_status
    update_fields = ["status", "updated_at"]
    if new_status == PurchaseOrder.CANCELLED:
        purchase.cancelled_by = user
        purchase.cancelled_at = timezone.now()
        purchase.cancel_reason = reason
        update_fields += ["cancelled_by", "cancelled_at", "cancel_reason"]
    purchase.save(update_fields=update_fields)
    return purchase


# ---------------------------------------------------------------------------
# Goods Receipt
# ---------------------------------------------------------------------------

def _recognize_payable(*, purchase):
    """See the module docstring's flagged design decision. Adds
    purchase.grand_total to the supplier's balance — caller is
    responsible for having already confirmed this is the first receipt
    against this purchase, and for calling this inside the same atomic
    transaction as the receipt it belongs to."""
    if purchase.grand_total <= 0:
        return
    supplier = Supplier.objects.select_for_update().get(pk=purchase.supplier_id)
    supplier.current_balance = supplier.current_balance + purchase.grand_total
    supplier.save(update_fields=["current_balance", "updated_at"])


def create_goods_receipt(*, purchase, lines, receipt_date=None, notes="", user=None):
    """
    `lines` is an iterable of {"purchase_item": PurchaseItem instance,
    "received_quantity": Decimal, "notes": str}.

    Atomic: the GoodsReceipt header, every GoodsReceiptItem, every
    inventory.services.receive_stock() call, the PurchaseItem running
    totals, the purchase's own status, and (on the first receipt) the
    supplier balance bump all happen together or not at all.
    """
    if purchase.status not in (PurchaseOrder.ORDERED, PurchaseOrder.PARTIALLY_RECEIVED):
        raise ValidationError(
            {"status": f"Cannot receive against a purchase in {purchase.status} status."}
        )
    if not lines:
        raise ValidationError({"lines": "At least one line is required."})

    with transaction.atomic():
        # MUST be checked before creating this receipt's own row below —
        # otherwise this query finds the very receipt it's sitting
        # inside of and "is this the first receipt?" is always false.
        # (This was a real bug: payable was never being recognized on
        # any receipt, ever, because of this exact ordering mistake.)
        is_first_receipt = not GoodsReceipt.objects.filter(
            purchase=purchase, status=GoodsReceipt.COMPLETED
        ).exists()

        receipt = GoodsReceipt.objects.create(
            organization=purchase.organization,
            purchase=purchase,
            supplier=purchase.supplier,
            receipt_date=receipt_date or timezone.localdate(),
            received_by=user,
            notes=notes,
        )

        for line in lines:
            purchase_item = PurchaseItem.objects.select_for_update().get(pk=line["purchase_item"].pk)
            quantity = Decimal(line["received_quantity"])

            if purchase_item.purchase_id != purchase.id:
                raise ValidationError({"purchase_item": "Item does not belong to this purchase."})
            if quantity <= 0:
                raise ValidationError({"received_quantity": "Must be greater than zero."})
            if quantity > purchase_item.pending_quantity:
                raise ValidationError(
                    {
                        "received_quantity": (
                            f"Cannot receive {quantity} — only "
                            f"{purchase_item.pending_quantity} pending for {purchase_item.item.name}."
                        )
                    }
                )

            # Pre-handover fix: inventory must receive the TRUE landed
            # cost (rate + this line's share of transport/other purchase
            # charges — see recalculate_purchase_totals), not just the
            # negotiated purchase rate. landed_unit_cost is kept in sync
            # by recalculate_purchase_totals on every item/header edit;
            # the `or purchase_item.rate` fallback only matters for a
            # PurchaseItem row that predates this field's migration and
            # was never recalculated since (the migration itself also
            # backfills landed_unit_cost = rate for existing rows, so
            # this is a defensive second layer, not the primary path).
            landed_unit_cost = purchase_item.landed_unit_cost or purchase_item.rate

            # Pre-handover fix ("2 TON became 2 KG" bug). purchase_item.unit
            # (what this line was actually entered/ordered in — e.g. TON)
            # can differ from purchase_item.item.unit (the item's own
            # stock-tracking unit — e.g. KG); `quantity` and
            # `landed_unit_cost` above are both in purchase_item.unit.
            # inventory_services.receive_stock(), like every other
            # controlled inventory operation, has no unit of its own — it
            # trusts its quantity/unit_cost arguments are ALREADY in
            # item.unit. Passing them straight through unconverted is
            # exactly what caused 2 TON to silently become 2 KG (and its
            # price to be off by the same factor in the other direction).
            # Convert both here, at the one point where a receipt's
            # purchase-unit numbers cross over into the inventory system's
            # item-unit numbers.
            quantity_in_item_unit = inventory_services.convert_to_item_unit(
                purchase_item.item, quantity, purchase_item.unit
            )
            landed_unit_cost_in_item_unit = inventory_services.convert_price_to_item_unit(
                purchase_item.item, landed_unit_cost, purchase_item.unit
            )

            _stock, movement = inventory_services.receive_stock(
                organization=purchase.organization,
                item=purchase_item.item,
                warehouse=purchase.warehouse,
                quantity=quantity_in_item_unit,
                unit_cost=landed_unit_cost_in_item_unit,
                reference=purchase.purchase_number,
                reason=f"Goods receipt against {purchase.purchase_number}",
                user=user,
            )

            # Keep Item.purchase_price in sync with reality: it's the
            # item master's "current cost" figure shown on the Inventory
            # Item page's Pricing card, and it must reflect what was
            # actually paid on the most recent real purchase (tied to
            # this specific purchase_number/"unique Purchase ID") rather
            # than staying frozen at whatever value was set once, by
            # hand, back when the item was first created — that
            # staleness is exactly what caused the item page to still
            # show an old price after a new purchase was received at a
            # different rate. This only updates from a REAL purchase
            # receipt (this function) — not from every generic
            # inventory.services.receive_stock() call (e.g. opening
            # balance or a manual, non-purchase receive), which have no
            # real negotiated purchase price to adopt.
            #
            # This deliberately does NOT touch selling_price: receiving
            # goods is a physical/logistics event that must always be
            # allowed to succeed, and silently guessing a new selling
            # price would be a pricing decision this function has no
            # business making. If this new cost now sits at or above the
            # item's existing selling_price, that becomes visible on the
            # item page (Selling price no longer exceeds Purchase price)
            # and ItemDetailSerializer.validate() below will require the
            # person to fix it the next time they edit either price.
            #
            # Pre-handover fix ("2 TON became 2 KG" bug): purchase_item.rate
            # is Rs per purchase_item.unit (e.g. Rs/ton), but
            # Item.purchase_price is documented as the item's own default
            # cost price — the same Rs-per-Item.unit basis as
            # selling_price/average_cost (Rs/kg). Assigning the raw rate
            # unconverted was the same bug as the quantity one, just on
            # the price side: buying at Rs 100,000/ton would have set the
            # item's "default cost per kg" to Rs 100,000.
            locked_item = Item.objects.select_for_update().get(pk=purchase_item.item_id)
            rate_in_item_unit = inventory_services.convert_price_to_item_unit(
                locked_item, purchase_item.rate, purchase_item.unit
            )
            if locked_item.purchase_price != rate_in_item_unit:
                locked_item.purchase_price = rate_in_item_unit
                locked_item.save(update_fields=["purchase_price", "updated_at"])

            GoodsReceiptItem.objects.create(
                organization=purchase.organization,
                goods_receipt=receipt,
                purchase_item=purchase_item,
                received_quantity=quantity,
                stock_movement=movement,
                notes=line.get("notes", ""),
            )

            purchase_item.received_quantity = purchase_item.received_quantity + quantity
            purchase_item.save(update_fields=["received_quantity", "updated_at"])

        if is_first_receipt:
            _recognize_payable(purchase=purchase)

        purchase.refresh_from_db()
        all_items = list(purchase.items.all())
        if all(item.received_quantity >= item.quantity for item in all_items):
            new_status = PurchaseOrder.RECEIVED
        else:
            new_status = PurchaseOrder.PARTIALLY_RECEIVED
        change_purchase_status(purchase=purchase, new_status=new_status, user=user)

        return receipt


# ---------------------------------------------------------------------------
# Purchase Returns
# ---------------------------------------------------------------------------

def create_purchase_return(
    *, purchase, lines, reason, user=None, return_date=None, notes="",
    deduction_amount=None, transport_charges=None,
):
    """
    `lines` is an iterable of {"purchase_item": PurchaseItem instance,
    "returned_quantity": Decimal, "condition": str, "notes": str}.

    Creates the return in REQUESTED status — no inventory or balance
    effect yet (see PurchaseReturn's docstring). Validates against
    `returnable_quantity` (received so far minus already returned), not
    against the original ordered quantity, per the module plan: you can
    only return what you actually received.

    `deduction_amount` (supplier's cut — restocking/handling fee) and
    `transport_charges` (cost of shipping the goods back) both come out
    of the refund: total_return_amount is the gross value of the
    returned lines minus both of these, and it's that NET figure
    process_purchase_return() later credits against the supplier's
    balance. Neither can make the refund negative.
    """
    if not lines:
        raise ValidationError({"lines": "At least one line is required."})

    deduction_amount = Decimal(deduction_amount or "0")
    transport_charges = Decimal(transport_charges or "0")
    if deduction_amount < 0 or transport_charges < 0:
        raise ValidationError({"deduction_amount": "Cannot be negative."})

    with transaction.atomic():
        purchase_return = PurchaseReturn.objects.create(
            organization=purchase.organization,
            purchase=purchase,
            supplier=purchase.supplier,
            return_date=return_date or timezone.localdate(),
            reason=reason,
            notes=notes,
            created_by=user,
        )

        gross_return_amount = Decimal("0.00")
        for line in lines:
            purchase_item = PurchaseItem.objects.select_for_update().get(pk=line["purchase_item"].pk)
            quantity = Decimal(line["returned_quantity"])

            if purchase_item.purchase_id != purchase.id:
                raise ValidationError({"purchase_item": "Item does not belong to this purchase."})
            if quantity <= 0:
                raise ValidationError({"returned_quantity": "Must be greater than zero."})
            if quantity > purchase_item.returnable_quantity:
                raise ValidationError(
                    {
                        "returned_quantity": (
                            f"Cannot return {quantity} — only "
                            f"{purchase_item.returnable_quantity} returnable for {purchase_item.item.name}."
                        )
                    }
                )

            rate = purchase_item.rate
            return_amount = quantity * rate
            gross_return_amount += return_amount

            PurchaseReturnItem.objects.create(
                organization=purchase.organization,
                purchase_return=purchase_return,
                purchase_item=purchase_item,
                returned_quantity=quantity,
                rate=rate,
                return_amount=return_amount,
                condition=line.get("condition", PurchaseReturnItem.GOOD),
                notes=line.get("notes", ""),
            )

        if deduction_amount + transport_charges > gross_return_amount:
            raise ValidationError(
                {"deduction_amount": "Deductions and transport cannot exceed the value being returned."}
            )

        purchase_return.deduction_amount = deduction_amount
        purchase_return.transport_charges = transport_charges
        purchase_return.total_return_amount = gross_return_amount - deduction_amount - transport_charges
        purchase_return.save(
            update_fields=["deduction_amount", "transport_charges", "total_return_amount", "updated_at"]
        )
        return purchase_return


def approve_purchase_return(*, purchase_return, user=None):
    if purchase_return.status != PurchaseReturn.REQUESTED:
        raise ValidationError(
            {"status": f"Only a Requested return can be approved (current: {purchase_return.status})."}
        )
    purchase_return.status = PurchaseReturn.APPROVED
    purchase_return.approved_by = user
    purchase_return.approved_at = timezone.now()
    purchase_return.save(update_fields=["status", "approved_by", "approved_at", "updated_at"])
    return purchase_return


def process_purchase_return(*, purchase_return, user=None):
    """
    APPROVED -> PROCESSED. This is the only step that actually decreases
    inventory and the supplier balance — mirrors
    inventory.services.complete_transfer()'s "only completion moves
    stock" pattern.
    """
    if purchase_return.status != PurchaseReturn.APPROVED:
        raise ValidationError(
            {"status": f"Only an Approved return can be processed (current: {purchase_return.status})."}
        )

    with transaction.atomic():
        purchase = purchase_return.purchase
        for return_item in purchase_return.items.select_related("purchase_item", "purchase_item__item"):
            purchase_item = return_item.purchase_item
            # Pre-handover fix ("2 TON became 2 KG" bug) — same issue as
            # create_goods_receipt, on the way stock leaves instead of
            # arrives: return_item.returned_quantity is in
            # purchase_item.unit, not necessarily purchase_item.item.unit.
            quantity_in_item_unit = inventory_services.convert_to_item_unit(
                purchase_item.item, return_item.returned_quantity, purchase_item.unit
            )
            _stock, movement = inventory_services.return_stock_to_supplier(
                organization=purchase.organization,
                item=purchase_item.item,
                warehouse=purchase.warehouse,
                quantity=quantity_in_item_unit,
                reference=purchase_return.return_number,
                reason=f"Purchase return against {purchase.purchase_number}",
                user=user,
            )
            return_item.stock_movement = movement
            return_item.save(update_fields=["stock_movement", "updated_at"])

            purchase_item.returned_quantity = purchase_item.returned_quantity + return_item.returned_quantity
            purchase_item.save(update_fields=["returned_quantity", "updated_at"])

        supplier = Supplier.objects.select_for_update().get(pk=purchase_return.supplier_id)
        supplier.current_balance = supplier.current_balance - purchase_return.total_return_amount
        supplier.save(update_fields=["current_balance", "updated_at"])

        purchase_return.status = PurchaseReturn.PROCESSED
        purchase_return.processed_by = user
        purchase_return.processed_at = timezone.now()
        purchase_return.save(update_fields=["status", "processed_by", "processed_at", "updated_at"])

        return purchase_return


def cancel_purchase_return(*, purchase_return, user=None):
    """REQUESTED or APPROVED -> CANCELLED. Nothing to reverse — a
    return that never reached PROCESSED never touched stock or balance."""
    if purchase_return.status not in (PurchaseReturn.REQUESTED, PurchaseReturn.APPROVED):
        raise ValidationError(
            {"status": f"Only a Requested or Approved return can be cancelled (current: {purchase_return.status})."}
        )
    purchase_return.status = PurchaseReturn.CANCELLED
    purchase_return.cancelled_by = user
    purchase_return.cancelled_at = timezone.now()
    purchase_return.save(update_fields=["status", "cancelled_by", "cancelled_at", "updated_at"])
    return purchase_return


# ---------------------------------------------------------------------------
# Payments
# ---------------------------------------------------------------------------

def record_purchase_payment(*, purchase, amount, method, payment_date=None, reference="", notes="", user=None):
    """
    Records a payment and keeps PurchaseOrder.amount_paid and
    Supplier.current_balance in sync in the same transaction. Rejected
    if it would overpay the purchase (amount_paid would exceed
    grand_total) — the module plan describes payments reducing an
    outstanding balance, not creating a credit.
    """
    amount = Decimal(amount)
    if amount <= 0:
        raise ValidationError({"amount": "Payment amount must be greater than zero."})
    if amount > purchase.balance_amount:
        raise ValidationError(
            {"amount": f"Payment of {amount} exceeds the outstanding balance of {purchase.balance_amount}."}
        )

    with transaction.atomic():
        purchase = PurchaseOrder.objects.select_for_update().get(pk=purchase.pk)
        if amount > purchase.balance_amount:
            raise ValidationError(
                {"amount": f"Payment of {amount} exceeds the outstanding balance of {purchase.balance_amount}."}
            )

        payment = PurchasePayment.objects.create(
            organization=purchase.organization,
            purchase=purchase,
            amount=amount,
            method=method,
            payment_date=payment_date or timezone.localdate(),
            reference=reference,
            notes=notes,
            recorded_by=user,
        )

        purchase.amount_paid = purchase.amount_paid + amount
        purchase.save(update_fields=["amount_paid", "updated_at"])
        recompute_payment_status(purchase)

        supplier = Supplier.objects.select_for_update().get(pk=purchase.supplier_id)
        supplier.current_balance = supplier.current_balance - amount
        supplier.save(update_fields=["current_balance", "updated_at"])

        return payment
