# Pre-handover fix — Unit-of-Measurement families (WEIGHT/VOLUME/LENGTH/
# COUNT/OTHER). Adds Item.measurement_family and the new compatible
# units (GRAM, MILLILITRE, CENTIMETRE, KILOMETRE) to Item.unit's
# choices, then backfills measurement_family for every existing row
# from its current `unit` — safe because every unit that could exist
# before this migration (pcs/kg/ton/litre/meter/box/bag) maps
# unambiguously to exactly one family; nothing existing changes meaning
# or value, only the new field is populated.

from django.db import migrations, models


UNIT_TO_FAMILY = {
    "kg": "weight",
    "ton": "weight",
    "gram": "weight",
    "litre": "volume",
    "millilitre": "volume",
    "meter": "length",
    "centimetre": "length",
    "kilometre": "length",
    "pcs": "count",
    "box": "other",
    "bag": "other",
}


def backfill_measurement_family(apps, schema_editor):
    Item = apps.get_model("inventory", "Item")
    for unit, family in UNIT_TO_FAMILY.items():
        Item.objects.filter(unit=unit).update(measurement_family=family)


def noop_reverse(apps, schema_editor):
    # Nothing to reverse — measurement_family is simply dropped by the
    # RemoveField this migration's own `migrations.AddField` implies on
    # unapply; there is no prior state to restore it to.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("inventory", "0005_stocktransfer"),
    ]

    operations = [
        migrations.AlterField(
            model_name="item",
            name="unit",
            field=models.CharField(
                choices=[
                    ("pcs", "Pieces"),
                    ("kg", "Kilogram"),
                    ("ton", "Ton"),
                    ("gram", "Gram"),
                    ("litre", "Litre"),
                    ("millilitre", "Millilitre"),
                    ("meter", "Meter"),
                    ("centimetre", "Centimetre"),
                    ("kilometre", "Kilometre"),
                    ("box", "Box"),
                    ("bag", "Bag"),
                ],
                default="pcs",
                help_text="Unit of measurement used for stock quantities — must belong to measurement_family",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="item",
            name="measurement_family",
            field=models.CharField(
                choices=[
                    ("weight", "Weight"),
                    ("volume", "Volume"),
                    ("length", "Length"),
                    ("count", "Count"),
                    ("other", "Other"),
                ],
                default="count",
                help_text=(
                    "Fixed measurement family (Weight/Volume/Length/Count/Other) — determines which "
                    "OTHER units Purchase/Sale lines for this item may use. Changing this on an item "
                    "that already has stock or transactions requires Owner verification (see "
                    "ItemDetailSerializer.validate)."
                ),
                max_length=20,
            ),
        ),
        migrations.RunPython(backfill_measurement_family, noop_reverse),
    ]
