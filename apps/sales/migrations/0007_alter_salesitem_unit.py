# Pre-handover fix — Unit-of-Measurement families. Pure choices-metadata
# sync: SalesItem.unit's own `choices=` list has to mirror the expanded
# Item.UNIT_CHOICES (new GRAM/MILLILITRE/CENTIMETRE/KILOMETRE entries) so
# Django's migration state matches the model. No column type,
# constraint, or data change — `choices` isn't enforced at the database
# level, only by Django/DRF validation.

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('sales', '0006_returned_payment_status'),
    ]

    operations = [
        migrations.AlterField(
            model_name='salesitem',
            name='unit',
            field=models.CharField(choices=[('pcs', 'Pieces'), ('kg', 'Kilogram'), ('ton', 'Ton'), ('gram', 'Gram'), ('litre', 'Litre'), ('millilitre', 'Millilitre'), ('meter', 'Meter'), ('centimetre', 'Centimetre'), ('kilometre', 'Kilometre'), ('box', 'Box'), ('bag', 'Bag')], default='pcs', max_length=20),
        ),
    ]
