from django.db import migrations, models


class Migration(migrations.Migration):
    """
    Finalizes the field split/cleanup now that 0004 has backfilled every
    existing row:

      - Removes `tax_number` (replaced by separate `cnic` and `ntn`
        fields — every non-empty value was already copied into `cnic` by
        0004, so nothing is silently lost).
      - Adds the (organization, customer_code) uniqueness constraint —
        deferred until now because every row is guaranteed to have a
        real, unique code only after 0004 runs.
    """

    dependencies = [
        ("customers", "0004_backfill_customer_data"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="customer",
            name="tax_number",
        ),
        migrations.AddConstraint(
            model_name="customer",
            constraint=models.UniqueConstraint(
                fields=("organization", "customer_code"), name="uniq_customer_code_per_org"
            ),
        ),
    ]
