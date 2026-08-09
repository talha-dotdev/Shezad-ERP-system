import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):
    """
    Adds the new Customer Information / Business Information / Opening
    Account fields requested for the Customers module improvements.

    `default=""` / `default="retail"` / etc. below are one-off values
    used ONLY to backfill any rows that already exist in the database
    when this migration runs — they are NOT present on the field
    definitions in models.py itself, so they don't become a permanent
    part of the schema's Python-level default. `customer_code` in
    particular is intentionally left blank ("") here; migration 0004
    backfills real, unique codes for any pre-existing rows, and
    Customer.save() generates one for every new row going forward.
    """

    dependencies = [
        ("customers", "0002_seed_permissions"),
    ]

    operations = [
        migrations.AddField(
            model_name="customer",
            name="customer_code",
            field=models.CharField(
                default="",
                editable=False,
                help_text="Auto-generated (e.g. CUST-0001). Never set by the client.",
                max_length=20,
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="customer",
            name="company_name",
            field=models.CharField(
                blank=True,
                default="",
                help_text="Relevant when customer_type is 'business'.",
                max_length=255,
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="customer",
            name="whatsapp",
            field=models.CharField(
                blank=True,
                default="",
                max_length=20,
                validators=[
                    django.core.validators.RegexValidator(
                        message="Enter a valid phone number (digits, spaces, '-' and a leading '+' only).",
                        regex="^\\+?[0-9\\-\\s]{7,20}$",
                    )
                ],
            ),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="customer",
            name="cnic",
            field=models.CharField(blank=True, default="", max_length=20, verbose_name="CNIC"),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="customer",
            name="ntn",
            field=models.CharField(blank=True, default="", max_length=20, verbose_name="NTN"),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="customer",
            name="province",
            field=models.CharField(blank=True, default="", max_length=100),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="customer",
            name="postal_code",
            field=models.CharField(blank=True, default="", max_length=20),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="customer",
            name="category",
            field=models.CharField(
                choices=[
                    ("retail", "Retail"),
                    ("wholesale", "Wholesale"),
                    ("distributor", "Distributor"),
                    ("contractor", "Contractor"),
                    ("corporate", "Corporate"),
                    ("other", "Other"),
                ],
                default="retail",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="customer",
            name="payment_terms",
            field=models.CharField(
                choices=[
                    ("cash", "Cash"),
                    ("due_on_receipt", "Due on Receipt"),
                    ("net_7", "7 Days"),
                    ("net_15", "15 Days"),
                    ("net_30", "30 Days"),
                    ("net_60", "60 Days"),
                ],
                default="cash",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="customer",
            name="opening_balance_type",
            field=models.CharField(
                choices=[("receivable", "Receivable"), ("advance", "Advance")],
                default="receivable",
                help_text="Receivable: customer owes this amount. Advance: customer has pre-paid this amount.",
                max_length=20,
            ),
        ),
        migrations.AddIndex(
            model_name="customer",
            index=models.Index(fields=["organization", "category"], name="customers_org_category_idx"),
        ),
        migrations.AddIndex(
            model_name="customer",
            index=models.Index(fields=["organization", "customer_type"], name="customers_org_type_idx"),
        ),
    ]
