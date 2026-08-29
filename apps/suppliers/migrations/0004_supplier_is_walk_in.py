# Hand-written for the same reason apps/purchases/migrations/0001_initial.py
# was — see that file's header comment for the full explanation. Verify with:
#   python manage.py makemigrations suppliers --check --dry-run

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("suppliers", "0003_alter_supplier_supplier_code"),
    ]

    operations = [
        migrations.AddField(
            model_name="supplier",
            name="is_walk_in",
            field=models.BooleanField(
                default=False,
                help_text=(
                    "True for a one-off/walk-in supplier created inline from a "
                    "Purchase (someone who shows up once or twice to sell goods, "
                    "not an ongoing supplier relationship). Still a real Supplier "
                    "row underneath — apps.purchases depends on a Supplier record "
                    "for payable/balance tracking, receipts, and returns — but "
                    "SupplierViewSet's list action excludes these from the main "
                    "Suppliers directory so they don't clutter it. Retrieving one "
                    "by ID (e.g. from a Purchase's detail page) still works "
                    "normally; only the list view filters them out."
                ),
            ),
        ),
    ]
