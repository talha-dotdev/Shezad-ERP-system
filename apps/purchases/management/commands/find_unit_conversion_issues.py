"""
Pre-handover fix — "2 TON became 2 KG" bug: historical bad-data finder.

READ-ONLY. Does not change any data. Per the fix brief's explicit
instruction — "DO NOT automatically modify historical production data
without understanding the impact... First identify affected records" —
this command only reports what it finds; it is deliberately NOT a data
migration.

What it looks for
------------------
Before this fix, apps.purchases.services.create_goods_receipt() and
process_purchase_return() passed a PurchaseItem's/PurchaseReturnItem's
raw quantity straight into apps.inventory.services.receive_stock()/
return_stock_to_supplier() whenever purchase_item.unit differed from
purchase_item.item.unit (both KG and TON are legal choices for either).

IMPORTANT: a receipt/return line where purchase_item.unit differs from
item.unit is NOT itself evidence of the bug — that is now the normal,
correctly-handled case (a 2-ton purchase against a kg-stocked item is
exactly what this fix supports). The only reliable signal that a
SPECIFIC historical line was actually affected is comparing what was
actually written to inventory — the linked StockMovement's own
`quantity` — against what the conversion says it should have been. If
they match, either there was nothing to convert (same unit) or it was
already converted correctly; only a mismatch is the bug. Since the kg
<-> ton factor is always 1000 (never 1), a genuinely converted value is
never accidentally equal to the raw, un-converted one for any nonzero
quantity, so this comparison cannot produce a false positive.

For each affected line, this reports:
  - the purchase/return, item, and organization
  - the quantity as it was actually recorded in Stock (bugged)
  - what it SHOULD have been, converted correctly
  - the resulting quantity understatement (or overstatement, if
    item.unit is the larger unit — e.g. an old PurchaseItem entered in
    KG against an item whose *own* unit was TON would have gone the
    other way)

Usage
-----
    python manage.py find_unit_conversion_issues
    python manage.py find_unit_conversion_issues --organization <uuid>

Recommended next step (NOT performed by this command)
-------------------------------------------------------
For each affected StockMovement this reports, decide case by case
whether to correct it with a new, explicit, audited adjustment (e.g.
apps.inventory.services.adjust_stock with a clear reason referencing
this bug and the original movement's id) rather than editing the old
StockMovement/Stock rows in place — this preserves the audit trail
this ERP is built around instead of quietly rewriting history. Average
cost will self-correct going forward as new, correctly-converted
receipts come in; already-affected Stock.average_cost values should be
reviewed by hand alongside the quantity correction, since the two are
linked (a wrong quantity was also blended into the running weighted
average at the time).
"""

from decimal import Decimal

from django.core.management.base import BaseCommand

from apps.inventory import services as inventory_services
from apps.inventory.models import Item
from apps.purchases.models import GoodsReceiptItem, PurchaseReturnItem


def _affected(unit_a, unit_b):
    """True if unit_a != unit_b and both are weight units — i.e. exactly
    the set of (from_unit, item.unit) pairs the old, unconverted code
    path would have gotten wrong."""
    weight_units = {Item.UNIT_KG, Item.UNIT_TON}
    return unit_a != unit_b and unit_a in weight_units and unit_b in weight_units


class Command(BaseCommand):
    help = "Read-only report of historical receipts/returns affected by the unit-conversion bug. Changes nothing."

    def add_arguments(self, parser):
        parser.add_argument("--organization", dest="organization_id", default=None, help="Limit to one organization's records.")

    def handle(self, *args, **options):
        org_id = options.get("organization_id")

        receipts = GoodsReceiptItem.objects.select_related(
            "purchase_item", "purchase_item__item", "purchase_item__purchase", "goods_receipt"
        )
        returns = PurchaseReturnItem.objects.select_related(
            "purchase_item", "purchase_item__item", "purchase_item__purchase", "purchase_return"
        )
        if org_id:
            receipts = receipts.filter(organization_id=org_id)
            returns = returns.filter(organization_id=org_id)

        found = 0

        self.stdout.write("=== Goods Receipts ===")
        for line in receipts:
            purchase_item = line.purchase_item
            item = purchase_item.item
            if not _affected(purchase_item.unit, item.unit):
                continue
            if line.stock_movement_id is None:
                continue
            recorded_raw = Decimal(line.received_quantity)
            correct = inventory_services.convert_to_item_unit(item, recorded_raw, purchase_item.unit)
            actual_movement_qty = line.stock_movement.quantity
            if actual_movement_qty == correct:
                continue  # already converted correctly — not the bug
            if actual_movement_qty != recorded_raw:
                # Doesn't match the bug's exact signature (raw,
                # unconverted value) OR the correct value — something
                # else changed this movement's quantity since. Report
                # it as "unexplained" rather than silently assuming
                # either possibility.
                self.stdout.write(
                    f"[Org {line.organization_id}] Purchase {purchase_item.purchase.purchase_number} / "
                    f"Receipt {line.goods_receipt_id} / Item '{item.name}': UNEXPLAINED MISMATCH — "
                    f"received_quantity={recorded_raw} {purchase_item.unit}, expected {correct} {item.unit}, "
                    f"but StockMovement {line.stock_movement_id} has quantity={actual_movement_qty}. "
                    "Needs manual review — does not match this bug's known signature."
                )
                found += 1
                continue
            found += 1
            self.stdout.write(
                f"[Org {line.organization_id}] Purchase {purchase_item.purchase.purchase_number} / "
                f"Receipt {line.goods_receipt_id} / Item '{item.name}':\n"
                f"    entered as {recorded_raw} {purchase_item.unit} — item's own unit is {item.unit}\n"
                f"    recorded in Stock as: {actual_movement_qty} {item.unit}  (BUG — unconverted)\n"
                f"    should have been:      {correct} {item.unit}\n"
                f"    StockMovement: {line.stock_movement_id}"
            )

        self.stdout.write("\n=== Purchase Returns ===")
        for line in returns:
            purchase_item = line.purchase_item
            item = purchase_item.item
            if not _affected(purchase_item.unit, item.unit):
                continue
            if line.stock_movement_id is None:
                continue
            recorded_raw = Decimal(line.returned_quantity)
            correct = inventory_services.convert_to_item_unit(item, recorded_raw, purchase_item.unit)
            actual_movement_qty = line.stock_movement.quantity
            # A supplier return is recorded as a NEGATIVE StockMovement
            # quantity (stock leaving) — see
            # inventory_services.return_stock_to_supplier — so "correct"
            # and "raw" are compared in their negated form here to match
            # that sign convention.
            if actual_movement_qty == -correct:
                continue  # already converted correctly — not the bug
            if actual_movement_qty != -recorded_raw:
                self.stdout.write(
                    f"[Org {line.organization_id}] Return {line.purchase_return.return_number} / "
                    f"Item '{item.name}': UNEXPLAINED MISMATCH — "
                    f"returned_quantity={recorded_raw} {purchase_item.unit}, expected -{correct} {item.unit}, "
                    f"but StockMovement {line.stock_movement_id} has quantity={actual_movement_qty}. "
                    "Needs manual review — does not match this bug's known signature."
                )
                found += 1
                continue
            found += 1
            self.stdout.write(
                f"[Org {line.organization_id}] Return {line.purchase_return.return_number} / "
                f"Item '{item.name}':\n"
                f"    entered as {recorded_raw} {purchase_item.unit} — item's own unit is {item.unit}\n"
                f"    recorded in Stock as: {actual_movement_qty} {item.unit}  (BUG — unconverted)\n"
                f"    should have been:      -{correct} {item.unit}\n"
                f"    StockMovement: {line.stock_movement_id}"
            )

        self.stdout.write(
            f"\n{found} affected line(s) found. This command changed nothing — "
            "see this file's module docstring for the recommended correction approach."
        )
