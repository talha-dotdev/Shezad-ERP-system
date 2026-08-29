"""
Pre-handover fix — backfills PurchaseItem.allocated_charges/
landed_unit_cost for rows that existed before those fields were added
(migration 0006). Without this, an already-created purchase would show
0.00 for both until its next edit happens to trigger
apps.purchases.services.recalculate_purchase_totals — this migration
runs that same value-based allocation logic once, immediately, for every
existing PurchaseOrder.

Deliberately does NOT import apps.purchases.services (importing live
app code from a migration is fragile — that function is free to change
shape later and would silently break this historical migration).
Instead it duplicates the same allocation logic inline against the
migration's own historical model snapshot, which is the safe, standard
Django data-migration pattern.
"""
from decimal import Decimal

from django.db import migrations


def backfill_landed_cost(apps, schema_editor):
    PurchaseOrder = apps.get_model("purchases", "PurchaseOrder")

    for purchase in PurchaseOrder.objects.all().iterator():
        items = list(purchase.items.all())
        if not items:
            continue

        base_value_total = sum((i.quantity * i.rate for i in items), Decimal("0.00"))
        extra_charges = purchase.transport_charges + purchase.other_charges

        allocated_so_far = Decimal("0.00")
        item_count = len(items)
        for index, item in enumerate(items):
            item_base_value = item.quantity * item.rate
            is_last = index == item_count - 1

            if extra_charges <= 0:
                allocated = Decimal("0.00")
            elif is_last:
                allocated = (extra_charges - allocated_so_far).quantize(Decimal("0.01"))
            elif base_value_total > 0:
                allocated = (extra_charges * item_base_value / base_value_total).quantize(Decimal("0.01"))
            else:
                allocated = (extra_charges / item_count).quantize(Decimal("0.01"))

            allocated_so_far += allocated
            item.allocated_charges = allocated
            item.landed_unit_cost = (
                ((item_base_value + allocated) / item.quantity).quantize(Decimal("0.01"))
                if item.quantity
                else item.rate
            )
            item.save(update_fields=["allocated_charges", "landed_unit_cost"])


def noop_reverse(apps, schema_editor):
    # Reversing would just reset both fields back to 0.00 — not worth a
    # real implementation; forward-only backfill.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("purchases", "0006_purchaseitem_allocated_charges_and_more"),
    ]

    operations = [
        migrations.RunPython(backfill_landed_cost, noop_reverse),
    ]
