# Pre-handover fix — unit-aware pricing / precision. Widens
# Item.purchase_price, Stock.average_cost, and StockMovement.unit_cost
# from 2 to 6 decimal places — pure precision increase, no data loss
# (every existing 2dp value fits exactly in 6dp). These are the
# canonical per-base-unit cost-basis fields every unit-equivalent price
# (GRAM/TON/ML/CM/...) is derived from; keeping them at 2dp meant the
# system was silently discarding exactly the precision those derived
# prices need before a person ever saw them.

import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('inventory', '0006_item_measurement_family'),
    ]

    operations = [
        migrations.AlterField(
            model_name='item',
            name='purchase_price',
            field=models.DecimalField(decimal_places=6, default=0, help_text="Default cost price used when receiving stock. Pre-handover fix (unit-aware pricing / precision): stored to 6 decimal places, not 2 — this is a derived per-base-unit cost basis (set from a purchase's converted, landed unit cost), and rounding it to whole cents immediately would lose exactly the precision a GRAM/ML/CM-equivalent price needs to be exact. Round only for display (frontend formatUnitPrice), never here.", max_digits=16, validators=[django.core.validators.MinValueValidator(0)]),
        ),
        migrations.AlterField(
            model_name='stock',
            name='average_cost',
            field=models.DecimalField(decimal_places=6, default=0, help_text='Weighted-average unit cost at this warehouse, for valuation. Pre-handover fix (unit-aware pricing / precision): stored to 6 decimal places, not 2 — this is THE canonical cost basis every unit-equivalent price (GRAM, TON, ML, CM, ...) is derived from; rounding it to whole cents here would silently discard precision no later calculation could ever recover. Round only for display, never for storage.', max_digits=16, validators=[django.core.validators.MinValueValidator(0)]),
        ),
        migrations.AlterField(
            model_name='stockmovement',
            name='unit_cost',
            field=models.DecimalField(blank=True, decimal_places=6, help_text='Cost per unit for this movement (e.g. purchase cost on a Receipt). Pre-handover fix (unit-aware pricing / precision): 6 decimal places, matching Stock.average_cost — this is the historical record of the exact cost basis at the moment of the movement.', max_digits=16, null=True, validators=[django.core.validators.MinValueValidator(0)]),
        ),
    ]
