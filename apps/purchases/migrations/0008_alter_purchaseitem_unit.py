# Pre-handover fix — Unit-of-Measurement families. Pure choices-metadata
# sync: PurchaseItem.unit's own `choices=` list has to mirror the
# expanded Item.UNIT_CHOICES (new GRAM/MILLILITRE/CENTIMETRE/KILOMETRE
# entries) so Django's migration state matches the model. No column
# type, constraint, or data change — `choices` isn't enforced at the
# database level, only by Django/DRF validation.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('purchases', '0007_backfill_landed_cost'),
    ]

    operations = [
        migrations.AlterField(
            model_name='purchaseitem',
            name='unit',
            field=models.CharField(choices=[('pcs', 'Pieces'), ('kg', 'Kilogram'), ('ton', 'Ton'), ('gram', 'Gram'), ('litre', 'Litre'), ('millilitre', 'Millilitre'), ('meter', 'Meter'), ('centimetre', 'Centimetre'), ('kilometre', 'Kilometre'), ('box', 'Box'), ('bag', 'Bag')], help_text='Copied from Item.unit at creation time; kept even if Item.unit later changes', max_length=20),
        ),
    ]
