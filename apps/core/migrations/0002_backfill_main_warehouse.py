from django.db import migrations


def backfill_main_warehouse(apps, schema_editor):
    """
    Organizations created before apps.core.signals'
    create_default_main_warehouse was activated never got a Warehouse
    row. Without at least one Warehouse, Inventory's Stock model (one
    row per item+warehouse pair) has nothing to attach to, which is
    exactly why previously-created Items never showed up on the Stock
    page — there was no warehouse to hold stock at. This one-time,
    idempotent backfill gives every existing Organization that doesn't
    already have a main warehouse a "Main Warehouse" row, matching what
    the signal now does automatically for new Organizations.
    """
    Organization = apps.get_model("core", "Organization")
    Warehouse = apps.get_model("core", "Warehouse")

    for organization in Organization.objects.all():
        if not Warehouse.objects.filter(organization=organization, is_main=True).exists():
            Warehouse.objects.create(
                organization=organization, name="Main Warehouse", is_main=True
            )


def noop_reverse(apps, schema_editor):
    # Deliberately not reversed — an Owner may have already renamed or
    # otherwise relied on this warehouse by the time this migration is
    # rolled back, so deleting it here could silently orphan Stock rows.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(backfill_main_warehouse, noop_reverse),
    ]
