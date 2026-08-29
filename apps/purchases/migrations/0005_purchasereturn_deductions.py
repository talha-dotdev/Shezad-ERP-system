# Hand-written for the same reason 0001_initial.py was — see that
# file's header comment. Verify with:
#   python manage.py makemigrations purchases --check --dry-run
#
# Renumbered 0004 -> 0005 during Sales+Purchases integration: this
# project's actual 0004 is the index-rename migration Django generated
# locally (0004_rename_goods_recei_organiz_182f22_idx_..._and_more),
# which this migration didn't know about when it was written. Depends
# on that migration instead of 0003 directly so both apply cleanly in
# sequence.

import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("purchases", "0004_rename_goods_recei_organiz_182f22_idx_goods_recei_organiz_c3e5ac_idx_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="purchasereturn",
            name="deduction_amount",
            field=models.DecimalField(
                decimal_places=2, default="0.00", max_digits=15,
                help_text="Amount the supplier deducts/keeps — e.g. a restocking or handling fee. Reduces the refund.",
                validators=[django.core.validators.MinValueValidator(0)],
            ),
        ),
        migrations.AddField(
            model_name="purchasereturn",
            name="transport_charges",
            field=models.DecimalField(
                decimal_places=2, default="0.00", max_digits=15,
                help_text="Cost of transporting the returned goods back to the supplier. Reduces the refund.",
                validators=[django.core.validators.MinValueValidator(0)],
            ),
        ),
        migrations.AlterField(
            model_name="purchasereturn",
            name="total_return_amount",
            field=models.DecimalField(
                decimal_places=2, default="0.00", max_digits=15,
                help_text=(
                    "NET refund/credit — sum of this return's PurchaseReturnItem.return_amount, "
                    "minus deduction_amount and transport_charges. This is the amount "
                    "process_purchase_return() actually credits against the supplier's balance: "
                    "deductions are money the supplier keeps, so they were never really owed back."
                ),
                validators=[django.core.validators.MinValueValidator(0)],
            ),
        ),
    ]
