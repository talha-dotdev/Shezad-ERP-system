"""
Controlled operations that are the ONLY sanctioned way to change
Stock.quantity (Inventory Phase 2/3).

Per the module plan: "Do not allow the frontend to simply modify
quantity directly without recording why." Every function here:
  1. Locks the affected Stock row(s) with select_for_update() inside a
     single atomic transaction, so concurrent operations on the same
     (item, warehouse) can't race each other into an inconsistent
     before/after quantity.
  2. Validates the resulting quantity is never negative (unless a
     future business rule explicitly opts in — none does yet).
  3. Writes exactly one StockMovement row (two for a transfer) in the
     same transaction as the Stock update, so a movement record and its
     quantity change can never be split by a failure — either both
     happen or neither does.

Views/serializers must call these functions rather than writing to
Stock.quantity themselves.
"""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.inventory.models import Item, Stock, StockMovement, StockTransfer

# Pre-handover fix ("2 TON became 2 KG" bug, then generalized into full
# Unit-of-Measurement families).
#
# Stock.quantity/Stock.average_cost, and therefore EVERY quantity/cost
# this module accepts (receive_stock, issue_stock,
# return_stock_from_customer, return_stock_to_supplier, adjust_stock),
# are always denominated in the Item's own canonical unit — Item.unit —
# with no unit of their own to say otherwise. But the modules that call
# into this one let a line pick a DIFFERENT unit than Item.unit, as long
# as it's in the same measurement FAMILY (Item.measurement_family —
# WEIGHT/VOLUME/LENGTH/COUNT/OTHER; see that field's docstring on
# apps.inventory.models.Item): apps.sales.SalesItem.unit (module spec
# Section 3/17 — sell "by the ton" against a kg-stocked item) and,
# identically, apps.purchases.PurchaseItem.unit (defaults to Item.unit
# at creation but is user-editable).
#
# convert_to_item_unit/convert_price_to_item_unit below are the single,
# shared place that conversion happens for every caller.
# apps.sales.services.convert_to_item_unit remains as a thin re-export
# so existing sales code/imports are untouched.
#
# validate_unit_for_item is the compatibility check on its own (no
# quantity/conversion involved) — used at the point a transaction line
# is first created/edited (before any stock actually moves), so an
# incompatible unit is rejected immediately with a clear message rather
# than only surfacing once someone tries to receive/deliver/return it.


def validate_unit_for_item(item, unit):
    """Raises ValidationError unless `unit` is in the same measurement
    family as `item` (Item.compatible_units_for_unit(item.unit)) — e.g.
    Oil (VOLUME) + KG is rejected, Copper (WEIGHT) + GRAM is allowed."""
    if unit not in Item.compatible_units_for_unit(item.unit):
        family_label = dict(Item.MEASUREMENT_FAMILY_CHOICES).get(item.measurement_family, item.measurement_family)
        unit_label = dict(Item.UNIT_CHOICES).get(unit, unit)
        raise ValidationError(
            {
                "unit": (
                    f"Invalid unit. '{item.name}' uses the {family_label.upper()} measurement "
                    f"family and {unit_label} is not compatible."
                )
            }
        )


def convert_to_item_unit(item, quantity, from_unit):
    """Converts `quantity` (given in `from_unit`) into the equivalent
    quantity in `item.unit` — the unit Stock.quantity/Stock.average_cost
    are tracked in. Raises ValidationError (via validate_unit_for_item)
    if `from_unit` isn't in the same measurement family as the item —
    same unit is always fine; otherwise the two units' fixed conversion
    factors (Item.UNIT_CONVERSION_FACTORS) are used to convert via a
    common per-family reference point (KG for weight, LITRE for volume,
    METER for length, PCS for count)."""
    quantity = Decimal(quantity)
    if from_unit == item.unit:
        return quantity
    validate_unit_for_item(item, from_unit)
    _family, from_factor = Item.UNIT_CONVERSION_FACTORS[from_unit]
    _family, item_factor = Item.UNIT_CONVERSION_FACTORS[item.unit]
    quantity_in_reference = quantity * from_factor
    return quantity_in_reference / item_factor


def convert_price_to_item_unit(item, price, from_unit):
    """
    The price-side counterpart of convert_to_item_unit — and just as
    necessary a part of the unit-conversion fix, since a price converts
    the OPPOSITE way quantity does: a bigger unit (a ton) means a bigger
    price for that one unit, not a smaller one. Rs 100,000/ton must
    become Rs 100/kg, not Rs 100,000/kg.

    `price` is per ONE `from_unit` (e.g. Rs/ton). Returns the equivalent
    price per one `item.unit` (e.g. Rs/kg), independent of any specific
    quantity actually being received/sold right now — dividing by "how
    many item.unit are in one from_unit" (convert_to_item_unit(item, 1,
    from_unit)) rather than deriving it from this transaction's own
    quantity keeps a per-unit rate (like PurchaseItem.landed_unit_cost
    or PurchaseItem.rate) a genuinely fixed, quantity-independent
    number, exactly like it already is in its original unit.

    Used for the PURCHASE direction: a transaction price entered in
    some other unit needs converting INTO the item's own base unit
    before it can be stored as/blended into Stock.average_cost.
    """
    price = Decimal(price)
    units_per_one_from_unit = convert_to_item_unit(item, Decimal("1"), from_unit)
    if units_per_one_from_unit == 0:
        return Decimal("0")
    return price / units_per_one_from_unit


def convert_price_from_item_unit(item, price_per_item_unit, to_unit):
    """
    Pre-handover fix (unit-aware pricing). The exact mathematical
    inverse of convert_price_to_item_unit, for the opposite direction:
    given a price already expressed per ONE `item.unit` — almost always
    Stock.average_cost, the canonical cost basis — returns the
    equivalent price per one `to_unit`. This is what Problem 2's "unit-
    aware pricing" needs: Copper's cost basis is Rs 120/KG; a Sale line
    entered in GRAM needs to know that's equivalent to Rs 0.12/GRAM
    WITHOUT ever overwriting or replacing the canonical Rs 120/KG value
    with the rounded/derived one (module brief: "the backend should NOT
    replace the original Rs 120/KG with an approximate rounded
    Rs 0.12/GRAM... always calculate from the canonical/base-unit cost")
    — every call recomputes fresh from whatever the current
    average_cost actually is, nothing derived is ever persisted.

    `price_per_item_unit` is per ONE `item.unit` (e.g. Rs/kg). Returns
    the equivalent price per one `to_unit` (e.g. Rs/gram) — multiplying
    by "how many item.unit are in one to_unit" (the mirror image of
    convert_price_to_item_unit's division by the same quantity).
    """
    price_per_item_unit = Decimal(price_per_item_unit)
    units_per_one_to_unit = convert_to_item_unit(item, Decimal("1"), to_unit)
    return price_per_item_unit * units_per_one_to_unit


def _get_or_create_locked_stock(*, organization, item, warehouse):
    """
    Returns the (locked) Stock row for (item, warehouse), creating it at
    zero quantity first if it doesn't exist yet — e.g. the first receipt
    for an item at a warehouse that has never held it before shouldn't
    require a separate "create the Stock row" step.
    """
    stock, _created = Stock.objects.get_or_create(
        organization=organization, item=item, warehouse=warehouse
    )
    # Re-fetch with the row lock held; get_or_create's own SELECT isn't
    # guaranteed to be the one under select_for_update.
    return Stock.objects.select_for_update().get(pk=stock.pk)


def get_locked_stock(*, organization, item, warehouse):
    """
    Public entry point onto `_get_or_create_locked_stock` for callers
    outside this module (Pre-handover fix, Problem 1) — apps.sales.services
    needs to lock a Stock row and read its current
    quantity/reserved_quantity/average_cost *before* deciding whether a
    sale can be confirmed, inside the same atomic transaction that then
    flips the sale to CONFIRMED. Locking here (rather than a plain read)
    is what makes that stock-availability check race-safe against a
    second, concurrent confirm of another sale for the same (item,
    warehouse): whichever request gets the row lock first sees the true
    current numbers; the second waits, then sees whatever the first one
    left behind, rather than both reading the same stale quantity.

    Does not itself change quantity or write a StockMovement — read/lock
    only. Creates the Stock row at zero first if it doesn't exist yet,
    same as every other controlled operation in this module, so a sale
    against an item that's never been stocked at this warehouse gets a
    real (zero) row to check against rather than an error.
    """
    return _get_or_create_locked_stock(organization=organization, item=item, warehouse=warehouse)


def receive_stock(*, organization, item, warehouse, quantity, unit_cost=None, reference="", reason="", user=None):
    """
    RECEIPT: increases quantity (e.g. purchase/receiving, opening
    balance). Updates the warehouse's weighted-average cost when
    unit_cost is provided.
    """
    quantity = Decimal(quantity)
    if quantity <= 0:
        raise ValidationError({"quantity": "Receipt quantity must be greater than zero."})

    with transaction.atomic():
        stock = _get_or_create_locked_stock(organization=organization, item=item, warehouse=warehouse)
        before = stock.quantity

        if unit_cost is not None:
            unit_cost = Decimal(unit_cost)
            existing_value = stock.quantity * stock.average_cost
            incoming_value = quantity * unit_cost
            new_total_qty = before + quantity
            stock.average_cost = (
                (existing_value + incoming_value) / new_total_qty if new_total_qty > 0 else Decimal("0")
            )

        stock.quantity = before + quantity
        stock.save(update_fields=["quantity", "average_cost", "updated_at"])

        movement = StockMovement.objects.create(
            organization=organization,
            item=item,
            warehouse=warehouse,
            movement_type=StockMovement.RECEIPT,
            quantity=quantity,
            before_quantity=before,
            after_quantity=stock.quantity,
            unit_cost=unit_cost,
            reference=reference,
            reason=reason,
            created_by=user,
        )
        return stock, movement


def return_stock_from_customer(*, organization, item, warehouse, quantity, reference="", reason="", user=None):
    """
    RETURN (from customer): increases quantity, same direction as
    receive_stock, but for goods coming back from a customer/branch
    rather than a fresh purchase — tagged with the RETURN movement type
    (already defined on StockMovement.MOVEMENT_TYPE_CHOICES) so the
    ledger distinguishes "we bought this" from "we got this back"
    instead of conflating both under RECEIPT.

    Deliberately does not touch Stock.average_cost the way receive_stock
    does with unit_cost: a return isn't a new purchase at a new cost, so
    it should not skew the item's weighted-average cost basis.

    Used by apps.sales (Sales Returns from a customer). See
    return_stock_to_supplier() below for the opposite-direction
    Purchases equivalent — the two were merged into distinctly-named
    functions during Sales+Purchases integration since both modules
    originally shipped a `return_stock()` with conflicting behavior.
    """
    quantity = Decimal(quantity)
    if quantity <= 0:
        raise ValidationError({"quantity": "Return quantity must be greater than zero."})

    with transaction.atomic():
        stock = _get_or_create_locked_stock(organization=organization, item=item, warehouse=warehouse)
        before = stock.quantity
        stock.quantity = before + quantity
        stock.save(update_fields=["quantity", "updated_at"])

        movement = StockMovement.objects.create(
            organization=organization,
            item=item,
            warehouse=warehouse,
            movement_type=StockMovement.RETURN,
            quantity=quantity,
            before_quantity=before,
            after_quantity=stock.quantity,
            reference=reference,
            reason=reason,
            created_by=user,
        )
        return stock, movement


def issue_stock(*, organization, item, warehouse, quantity, reference="", reason="", user=None):
    """ISSUE: decreases quantity (sale/consumption/issue). Rejected if
    it would take quantity below zero."""
    quantity = Decimal(quantity)
    if quantity <= 0:
        raise ValidationError({"quantity": "Issue quantity must be greater than zero."})

    with transaction.atomic():
        stock = _get_or_create_locked_stock(organization=organization, item=item, warehouse=warehouse)
        before = stock.quantity
        after = before - quantity
        if after < 0:
            raise ValidationError(
                {"quantity": f"Insufficient stock: only {before} available, cannot issue {quantity}."}
            )

        stock.quantity = after
        stock.save(update_fields=["quantity", "updated_at"])

        movement = StockMovement.objects.create(
            organization=organization,
            item=item,
            warehouse=warehouse,
            movement_type=StockMovement.ISSUE,
            quantity=-quantity,
            before_quantity=before,
            after_quantity=after,
            reference=reference,
            reason=reason,
            created_by=user,
        )
        return stock, movement


def return_stock_to_supplier(*, organization, item, warehouse, quantity, reference="", reason="", user=None):
    """
    RETURN (to supplier): decreases quantity — goods physically leaving
    the warehouse back to a supplier (as opposed to ISSUE, which is a
    sale/consumption leaving to a customer). Structurally identical to
    issue_stock() — same locking, same "cannot go negative" rule — just
    recorded under the existing StockMovement.RETURN type instead of
    ISSUE, so returns are distinguishable from sales/consumption in the
    ledger.

    Used by apps.purchases (Purchase Returns to a supplier). Rejected if
    it would take quantity below zero, same as issue_stock().

    NOTE: named distinctly from return_stock_from_customer() below —
    apps.sales and apps.purchases both originally shipped a function
    called `return_stock()` in this shared file, but with opposite
    directions (sales: goods coming back in, increasing quantity;
    purchases: goods going back out, decreasing quantity). They were
    renamed here, during Sales+Purchases integration, to coexist;
    behavior of each is otherwise unchanged from its original module.
    """
    quantity = Decimal(quantity)
    if quantity <= 0:
        raise ValidationError({"quantity": "Return quantity must be greater than zero."})

    with transaction.atomic():
        stock = _get_or_create_locked_stock(organization=organization, item=item, warehouse=warehouse)
        before = stock.quantity
        after = before - quantity
        if after < 0:
            raise ValidationError(
                {"quantity": f"Insufficient stock: only {before} available, cannot return {quantity}."}
            )

        stock.quantity = after
        stock.save(update_fields=["quantity", "updated_at"])

        movement = StockMovement.objects.create(
            organization=organization,
            item=item,
            warehouse=warehouse,
            movement_type=StockMovement.RETURN,
            quantity=-quantity,
            before_quantity=before,
            after_quantity=after,
            reference=reference,
            reason=reason,
            created_by=user,
        )
        return stock, movement


def adjust_stock(*, organization, item, warehouse, counted_quantity, reason="", reference="", user=None):
    """
    ADJUSTMENT: sets quantity to a physical-count result, e.g. after a
    stocktake. `counted_quantity` is the new absolute quantity, not a
    delta — the delta (and its sign) is derived and stored on the
    movement so the ledger still reads as a signed change.
    """
    counted_quantity = Decimal(counted_quantity)
    if counted_quantity < 0:
        raise ValidationError({"counted_quantity": "Counted quantity cannot be negative."})
    if not reason:
        raise ValidationError({"reason": "A reason is required for stock adjustments."})

    with transaction.atomic():
        stock = _get_or_create_locked_stock(organization=organization, item=item, warehouse=warehouse)
        before = stock.quantity
        delta = counted_quantity - before

        stock.quantity = counted_quantity
        stock.save(update_fields=["quantity", "updated_at"])

        movement = StockMovement.objects.create(
            organization=organization,
            item=item,
            warehouse=warehouse,
            movement_type=StockMovement.ADJUSTMENT,
            quantity=delta,
            before_quantity=before,
            after_quantity=counted_quantity,
            reference=reference,
            reason=reason,
            created_by=user,
        )
        return stock, movement


def transfer_stock(*, organization, item, source_warehouse, destination_warehouse, quantity, reference="", reason="", user=None):
    """
    Moves `quantity` of `item` from source_warehouse to
    destination_warehouse, atomically. Writes a TRANSFER_OUT movement
    at the source and a TRANSFER_IN movement at the destination,
    cross-linked via related_movement so either side leads to the
    other. If either half fails (e.g. insufficient stock at source),
    the whole transaction rolls back — neither Stock row changes and
    neither movement is written (module plan: "If the transfer fails
    halfway through, the database should not end up with inconsistent
    quantities").

    This is the low-level primitive called by complete_transfer() once
    a StockTransfer reaches PENDING and is completed — it does not
    know about StockTransfer at all, so it stays usable on its own too.
    """
    if source_warehouse.pk == destination_warehouse.pk:
        raise ValidationError({"destination_warehouse": "Source and destination warehouse must be different."})

    quantity = Decimal(quantity)
    if quantity <= 0:
        raise ValidationError({"quantity": "Transfer quantity must be greater than zero."})

    with transaction.atomic():
        source_stock = _get_or_create_locked_stock(
            organization=organization, item=item, warehouse=source_warehouse
        )
        source_before = source_stock.quantity
        source_after = source_before - quantity
        if source_after < 0:
            raise ValidationError(
                {"quantity": f"Insufficient stock at source: only {source_before} available."}
            )

        destination_stock = _get_or_create_locked_stock(
            organization=organization, item=item, warehouse=destination_warehouse
        )
        destination_before = destination_stock.quantity
        destination_after = destination_before + quantity

        source_stock.quantity = source_after
        source_stock.save(update_fields=["quantity", "updated_at"])

        destination_stock.quantity = destination_after
        destination_stock.save(update_fields=["quantity", "updated_at"])

        out_movement = StockMovement.objects.create(
            organization=organization,
            item=item,
            warehouse=source_warehouse,
            movement_type=StockMovement.TRANSFER_OUT,
            quantity=-quantity,
            before_quantity=source_before,
            after_quantity=source_after,
            reference=reference,
            reason=reason,
            created_by=user,
        )
        in_movement = StockMovement.objects.create(
            organization=organization,
            item=item,
            warehouse=destination_warehouse,
            movement_type=StockMovement.TRANSFER_IN,
            quantity=quantity,
            before_quantity=destination_before,
            after_quantity=destination_after,
            reference=reference,
            reason=reason,
            created_by=user,
            related_movement=out_movement,
        )
        out_movement.related_movement = in_movement
        out_movement.save(update_fields=["related_movement"])

        return source_stock, destination_stock, out_movement, in_movement


def submit_transfer(*, transfer, user=None):
    """DRAFT -> PENDING. No stock effect — just marks the transfer as
    ready to be completed. Only touches status; still just metadata."""
    if transfer.status != StockTransfer.DRAFT:
        raise ValidationError(
            {"status": f"Only a Draft transfer can be submitted (current status: {transfer.status})."}
        )
    transfer.status = StockTransfer.PENDING
    transfer.save(update_fields=["status", "updated_at"])
    return transfer


def complete_transfer(*, transfer, user=None):
    """
    PENDING -> COMPLETED. This is the only step that actually moves
    Stock.quantity — it calls transfer_stock() for the real atomic
    move, then updates the StockTransfer row (status + movement links
    + completed_at/by) in the SAME transaction, so a transfer can never
    end up COMPLETED without its movements, or vice versa.

    Insufficient stock at completion time (not at creation/submission
    time) fails the whole operation — stock levels may have changed
    between when the transfer was drafted and now, so the check has to
    happen here, against current numbers.
    """
    if transfer.status != StockTransfer.PENDING:
        raise ValidationError(
            {"status": f"Only a Pending transfer can be completed (current status: {transfer.status})."}
        )

    with transaction.atomic():
        _source_stock, _destination_stock, out_movement, in_movement = transfer_stock(
            organization=transfer.organization,
            item=transfer.item,
            source_warehouse=transfer.source_warehouse,
            destination_warehouse=transfer.destination_warehouse,
            quantity=transfer.quantity,
            reference=transfer.reference,
            reason=transfer.reason or "Warehouse transfer",
            user=user,
        )
        transfer.status = StockTransfer.COMPLETED
        transfer.out_movement = out_movement
        transfer.in_movement = in_movement
        transfer.completed_by = user
        transfer.completed_at = timezone.now()
        transfer.save(
            update_fields=[
                "status", "out_movement", "in_movement", "completed_by", "completed_at", "updated_at",
            ]
        )
    return transfer


def cancel_transfer(*, transfer, user=None):
    """DRAFT or PENDING -> CANCELLED. No stock effect (a transfer that
    never reached COMPLETED never touched Stock.quantity, so there's
    nothing to reverse — it's simply marked terminal)."""
    if transfer.status not in (StockTransfer.DRAFT, StockTransfer.PENDING):
        raise ValidationError(
            {"status": f"Only a Draft or Pending transfer can be cancelled (current status: {transfer.status})."}
        )
    transfer.status = StockTransfer.CANCELLED
    transfer.cancelled_by = user
    transfer.cancelled_at = timezone.now()
    transfer.save(update_fields=["status", "cancelled_by", "cancelled_at", "updated_at"])
    return transfer
