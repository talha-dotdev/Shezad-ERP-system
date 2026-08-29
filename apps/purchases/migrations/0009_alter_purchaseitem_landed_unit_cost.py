# Pre-handover fix — unit-aware pricing / precision. Widens
# PurchaseItem.landed_unit_cost from 2 to 6 decimal places — pure
# precision increase, no data loss (every existing 2dp value fits
# exactly in 6dp). This stops recalculate_purchase_totals from having
# to round the true landed-cost-per-unit division result down to whole
# cents before it's even used as the cost basis passed into
# Stock.average_cost.

from decimal import Decimal
import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('purchases', '0008_alter_purchaseitem_unit'),
    ]

    operations = [
        migrations.AlterField(
            model_name='purchaseitem',
            name='landed_unit_cost',
            field=models.DecimalField(decimal_places=6, default=Decimal('0.00'), help_text='(quantity * rate + allocated_charges) / quantity — the TRUE per-unit cost once transport/other purchase charges are allocated in. This is what apps.purchases.services.create_goods_receipt passes to apps.inventory.services.receive_stock() as unit_cost — NOT `rate` — so Stock.average_cost reflects the full landed cost, not just the negotiated purchase price.', max_digits=16, validators=[django.core.validators.MinValueValidator(0)]),
        ),
    ]
