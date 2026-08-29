# Hand-written to mirror Django's auto-generated migration format exactly
# (apps.purchases.models field-for-field). This sandbox has no network
# access to install Django itself, so this could not be produced by
# actually running `manage.py makemigrations`. Before relying on it,
# run in your local environment:
#
#   python manage.py makemigrations purchases --check --dry-run
#
# If Django reports any further changes needed, run
# `python manage.py makemigrations purchases` for real and it will
# either confirm this file (no-op) or generate the small delta —
# in which case paste the output back and it'll get fixed here.

import uuid

import django.core.validators
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models

import apps.purchases.models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("core", "0002_backfill_main_warehouse"),
        ("suppliers", "0003_alter_supplier_supplier_code"),
        ("inventory", "0005_stocktransfer"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="PurchaseOrder",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("purchase_number", models.CharField(blank=True, help_text="Auto-generated, e.g. PUR-2026-0001", max_length=30)),
                ("order_date", models.DateField(default=django.utils.timezone.now)),
                ("expected_delivery_date", models.DateField(blank=True, null=True)),
                ("status", models.CharField(choices=[("DRAFT", "Draft"), ("ORDERED", "Ordered"), ("PARTIALLY_RECEIVED", "Partially Received"), ("RECEIVED", "Received"), ("COMPLETED", "Completed"), ("CANCELLED", "Cancelled")], default="DRAFT", max_length=20)),
                ("payment_status", models.CharField(choices=[("UNPAID", "Unpaid"), ("PARTIALLY_PAID", "Partially Paid"), ("PAID", "Paid"), ("OVERDUE", "Overdue")], default="UNPAID", max_length=20)),
                ("payment_method", models.CharField(blank=True, choices=[("cash", "Cash"), ("bank_transfer", "Bank Transfer"), ("check", "Check"), ("online", "Online Payment")], max_length=20)),
                ("payment_terms_days", models.PositiveIntegerField(default=0, help_text="Copied from Supplier.payment_terms_days at creation time; 0 = due on receipt")),
                ("due_date", models.DateField(blank=True, null=True)),
                ("subtotal", models.DecimalField(decimal_places=2, default="0.00", max_digits=15, validators=[django.core.validators.MinValueValidator(0)])),
                ("discount_amount", models.DecimalField(decimal_places=2, default="0.00", max_digits=15, validators=[django.core.validators.MinValueValidator(0)])),
                ("tax_amount", models.DecimalField(decimal_places=2, default="0.00", max_digits=15, validators=[django.core.validators.MinValueValidator(0)])),
                ("transport_charges", models.DecimalField(decimal_places=2, default="0.00", max_digits=15, validators=[django.core.validators.MinValueValidator(0)])),
                ("other_charges", models.DecimalField(decimal_places=2, default="0.00", max_digits=15, validators=[django.core.validators.MinValueValidator(0)])),
                ("grand_total", models.DecimalField(decimal_places=2, default="0.00", max_digits=15, validators=[django.core.validators.MinValueValidator(0)])),
                ("amount_paid", models.DecimalField(decimal_places=2, default="0.00", help_text="Denormalized sum of this purchase's PurchasePayment rows", max_digits=15, validators=[django.core.validators.MinValueValidator(0)])),
                ("notes", models.TextField(blank=True)),
                ("internal_remarks", models.TextField(blank=True, help_text="Internal-only remarks, not shown on printed invoice")),
                ("cancelled_at", models.DateTimeField(blank=True, null=True)),
                ("cancel_reason", models.TextField(blank=True)),
                ("cancelled_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="cancelled_purchase_orders", to=settings.AUTH_USER_MODEL)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="created_purchase_orders", to=settings.AUTH_USER_MODEL)),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="%(app_label)s_%(class)s_set", to="core.organization")),
                ("supplier", models.ForeignKey(help_text="Existing Supplier record — not duplicated here", on_delete=django.db.models.deletion.PROTECT, related_name="purchase_orders", to="suppliers.supplier")),
                ("warehouse", models.ForeignKey(help_text="Warehouse/location goods will be received into", on_delete=django.db.models.deletion.PROTECT, related_name="purchase_orders", to="core.warehouse")),
            ],
            options={
                "verbose_name": "Purchase Order",
                "verbose_name_plural": "Purchase Orders",
                "db_table": "purchase_orders",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="PurchaseItem",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("quantity", models.DecimalField(decimal_places=2, help_text="Originally ordered quantity — never edited after creation", max_digits=14, validators=[django.core.validators.MinValueValidator("0.01")])),
                ("unit", models.CharField(choices=[("pcs", "Pieces"), ("kg", "Kilogram"), ("ton", "Ton"), ("litre", "Litre"), ("meter", "Meter"), ("box", "Box"), ("bag", "Bag")], help_text="Copied from Item.unit at creation time; kept even if Item.unit later changes", max_length=20)),
                ("rate", models.DecimalField(decimal_places=2, max_digits=14, validators=[django.core.validators.MinValueValidator(0)])),
                ("discount_amount", models.DecimalField(decimal_places=2, default="0.00", max_digits=14, validators=[django.core.validators.MinValueValidator(0)])),
                ("tax_amount", models.DecimalField(decimal_places=2, default="0.00", max_digits=14, validators=[django.core.validators.MinValueValidator(0)])),
                ("line_total", models.DecimalField(decimal_places=2, default="0.00", help_text="(quantity * rate) - discount_amount + tax_amount — calculated server-side in Stage 2", max_digits=15, validators=[django.core.validators.MinValueValidator(0)])),
                ("received_quantity", models.DecimalField(decimal_places=2, default="0.00", help_text="Denormalized running total from GoodsReceiptItem rows", max_digits=14, validators=[django.core.validators.MinValueValidator(0)])),
                ("returned_quantity", models.DecimalField(decimal_places=2, default="0.00", help_text="Denormalized running total from PurchaseReturnItem rows", max_digits=14, validators=[django.core.validators.MinValueValidator(0)])),
                ("notes", models.TextField(blank=True)),
                ("item", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="purchase_items", to="inventory.item")),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="%(app_label)s_%(class)s_set", to="core.organization")),
                ("purchase", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="items", to="purchases.purchaseorder")),
            ],
            options={
                "verbose_name": "Purchase Item",
                "verbose_name_plural": "Purchase Items",
                "db_table": "purchase_items",
                "ordering": ["created_at"],
            },
        ),
        migrations.CreateModel(
            name="GoodsReceipt",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("receipt_number", models.CharField(blank=True, help_text="Auto-generated, e.g. GR-2026-0001", max_length=30)),
                ("receipt_date", models.DateField(default=django.utils.timezone.now)),
                ("status", models.CharField(choices=[("COMPLETED", "Completed"), ("CANCELLED", "Cancelled")], default="COMPLETED", max_length=20)),
                ("notes", models.TextField(blank=True)),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="%(app_label)s_%(class)s_set", to="core.organization")),
                ("purchase", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="goods_receipts", to="purchases.purchaseorder")),
                ("received_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="goods_receipts_received", to=settings.AUTH_USER_MODEL)),
                ("supplier", models.ForeignKey(help_text="Denormalized from purchase.supplier at creation time for query convenience", on_delete=django.db.models.deletion.PROTECT, related_name="goods_receipts", to="suppliers.supplier")),
            ],
            options={
                "verbose_name": "Goods Receipt",
                "verbose_name_plural": "Goods Receipts",
                "db_table": "goods_receipts",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="GoodsReceiptItem",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("received_quantity", models.DecimalField(decimal_places=2, max_digits=14, validators=[django.core.validators.MinValueValidator("0.01")])),
                ("notes", models.TextField(blank=True)),
                ("goods_receipt", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="items", to="purchases.goodsreceipt")),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="%(app_label)s_%(class)s_set", to="core.organization")),
                ("purchase_item", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="goods_receipt_items", to="purchases.purchaseitem")),
                ("stock_movement", models.ForeignKey(blank=True, help_text="The RECEIPT StockMovement this line produced via inventory.services.receive_stock()", null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="+", to="inventory.stockmovement")),
            ],
            options={
                "verbose_name": "Goods Receipt Item",
                "verbose_name_plural": "Goods Receipt Items",
                "db_table": "goods_receipt_items",
                "ordering": ["created_at"],
            },
        ),
        migrations.CreateModel(
            name="PurchaseReturn",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("return_number", models.CharField(blank=True, help_text="Auto-generated, e.g. PRET-2026-0001", max_length=30)),
                ("return_date", models.DateField(default=django.utils.timezone.now)),
                ("reason", models.TextField(help_text="Why goods are being returned, e.g. quality issue")),
                ("status", models.CharField(choices=[("REQUESTED", "Requested"), ("APPROVED", "Approved"), ("PROCESSED", "Processed"), ("CANCELLED", "Cancelled")], default="REQUESTED", max_length=20)),
                ("total_return_amount", models.DecimalField(decimal_places=2, default="0.00", help_text="Sum of this return's PurchaseReturnItem.return_amount — calculated server-side in Stage 2", max_digits=15, validators=[django.core.validators.MinValueValidator(0)])),
                ("notes", models.TextField(blank=True)),
                ("approved_at", models.DateTimeField(blank=True, null=True)),
                ("processed_at", models.DateTimeField(blank=True, null=True)),
                ("cancelled_at", models.DateTimeField(blank=True, null=True)),
                ("approved_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="approved_purchase_returns", to=settings.AUTH_USER_MODEL)),
                ("cancelled_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="cancelled_purchase_returns", to=settings.AUTH_USER_MODEL)),
                ("created_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="created_purchase_returns", to=settings.AUTH_USER_MODEL)),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="%(app_label)s_%(class)s_set", to="core.organization")),
                ("processed_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="processed_purchase_returns", to=settings.AUTH_USER_MODEL)),
                ("purchase", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="returns", to="purchases.purchaseorder")),
                ("supplier", models.ForeignKey(help_text="Denormalized from purchase.supplier at creation time for query convenience", on_delete=django.db.models.deletion.PROTECT, related_name="purchase_returns", to="suppliers.supplier")),
            ],
            options={
                "verbose_name": "Purchase Return",
                "verbose_name_plural": "Purchase Returns",
                "db_table": "purchase_returns",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="PurchaseReturnItem",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("returned_quantity", models.DecimalField(decimal_places=2, max_digits=14, validators=[django.core.validators.MinValueValidator("0.01")])),
                ("rate", models.DecimalField(decimal_places=2, help_text="Copied from the original PurchaseItem.rate at creation time", max_digits=14, validators=[django.core.validators.MinValueValidator(0)])),
                ("return_amount", models.DecimalField(decimal_places=2, default="0.00", help_text="returned_quantity * rate (+/- tax adjustment) — calculated server-side in Stage 2", max_digits=15, validators=[django.core.validators.MinValueValidator(0)])),
                ("condition", models.CharField(choices=[("GOOD", "Good"), ("DAMAGED", "Damaged"), ("DEFECTIVE", "Defective"), ("WRONG_ITEM", "Wrong Item")], default="GOOD", max_length=20)),
                ("notes", models.TextField(blank=True)),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="%(app_label)s_%(class)s_set", to="core.organization")),
                ("purchase_item", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="return_items", to="purchases.purchaseitem")),
                ("purchase_return", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="items", to="purchases.purchasereturn")),
                ("stock_movement", models.ForeignKey(blank=True, help_text="The RETURN StockMovement this line produced via inventory.services.return_stock_to_supplier()", null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="+", to="inventory.stockmovement")),
            ],
            options={
                "verbose_name": "Purchase Return Item",
                "verbose_name_plural": "Purchase Return Items",
                "db_table": "purchase_return_items",
                "ordering": ["created_at"],
            },
        ),
        migrations.CreateModel(
            name="PurchasePayment",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("amount", models.DecimalField(decimal_places=2, max_digits=15, validators=[django.core.validators.MinValueValidator("0.01")])),
                ("method", models.CharField(choices=[("cash", "Cash"), ("bank_transfer", "Bank Transfer"), ("check", "Check"), ("online", "Online Payment")], max_length=20)),
                ("payment_date", models.DateField(default=django.utils.timezone.now)),
                ("reference", models.CharField(blank=True, help_text="Cheque no. / transaction ref, etc.", max_length=100)),
                ("notes", models.TextField(blank=True)),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="%(app_label)s_%(class)s_set", to="core.organization")),
                ("purchase", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="payments", to="purchases.purchaseorder")),
                ("recorded_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="recorded_purchase_payments", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "Purchase Payment",
                "verbose_name_plural": "Purchase Payments",
                "db_table": "purchase_payments",
                "ordering": ["-payment_date", "-created_at"],
            },
        ),
        migrations.CreateModel(
            name="SupplierBill",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("file", models.FileField(help_text="Original supplier bill/invoice — PDF, JPG, JPEG, or PNG", upload_to=apps.purchases.models._supplier_bill_upload_path, validators=[django.core.validators.FileExtensionValidator(allowed_extensions=["pdf", "jpg", "jpeg", "png"])])),
                ("original_filename", models.CharField(blank=True, max_length=255)),
                ("is_active", models.BooleanField(default=True, help_text="Exactly one active bill per purchase is the one shown/downloaded by default")),
                ("deleted_at", models.DateTimeField(blank=True, help_text="Soft-delete timestamp — SupplierDocument-style, kept for audit rather than hard-deleted", null=True)),
                ("deleted_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="+", to=settings.AUTH_USER_MODEL)),
                ("organization", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="%(app_label)s_%(class)s_set", to="core.organization")),
                ("purchase", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="supplier_bills", to="purchases.purchaseorder")),
                ("replaced_by", models.ForeignKey(blank=True, help_text="Set on the old row when a newer SupplierBill supersedes it", null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="replaces", to="purchases.supplierbill")),
                ("uploaded_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="uploaded_supplier_bills", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "verbose_name": "Supplier Bill",
                "verbose_name_plural": "Supplier Bills",
                "db_table": "purchase_supplier_bills",
                "ordering": ["-created_at"],
            },
        ),
        migrations.AddIndex(
            model_name="purchaseorder",
            index=models.Index(fields=["organization", "status"], name="purchase_or_organiz_a6f4d1_idx"),
        ),
        migrations.AddIndex(
            model_name="purchaseorder",
            index=models.Index(fields=["organization", "payment_status"], name="purchase_or_organiz_b2c8e2_idx"),
        ),
        migrations.AddIndex(
            model_name="purchaseorder",
            index=models.Index(fields=["organization", "supplier"], name="purchase_or_organiz_c39a77_idx"),
        ),
        migrations.AddIndex(
            model_name="purchaseorder",
            index=models.Index(fields=["organization", "purchase_number"], name="purchase_or_organiz_d47b88_idx"),
        ),
        migrations.AddIndex(
            model_name="purchaseorder",
            index=models.Index(fields=["organization", "order_date"], name="purchase_or_organiz_e58c99_idx"),
        ),
        migrations.AddConstraint(
            model_name="purchaseorder",
            constraint=models.UniqueConstraint(fields=("organization", "purchase_number"), name="uniq_purchase_number_per_org"),
        ),
        migrations.AddIndex(
            model_name="purchaseitem",
            index=models.Index(fields=["organization", "purchase"], name="purchase_it_organiz_f60d00_idx"),
        ),
        migrations.AddIndex(
            model_name="purchaseitem",
            index=models.Index(fields=["organization", "item"], name="purchase_it_organiz_071e11_idx"),
        ),
        migrations.AddIndex(
            model_name="goodsreceipt",
            index=models.Index(fields=["organization", "purchase"], name="goods_recei_organiz_182f22_idx"),
        ),
        migrations.AddIndex(
            model_name="goodsreceipt",
            index=models.Index(fields=["organization", "receipt_date"], name="goods_recei_organiz_293033_idx"),
        ),
        migrations.AddConstraint(
            model_name="goodsreceipt",
            constraint=models.UniqueConstraint(fields=("organization", "receipt_number"), name="uniq_receipt_number_per_org"),
        ),
        migrations.AddIndex(
            model_name="goodsreceiptitem",
            index=models.Index(fields=["organization", "goods_receipt"], name="goods_recei_organiz_3a4144_idx"),
        ),
        migrations.AddIndex(
            model_name="goodsreceiptitem",
            index=models.Index(fields=["organization", "purchase_item"], name="goods_recei_organiz_4b5255_idx"),
        ),
        migrations.AddIndex(
            model_name="purchasereturn",
            index=models.Index(fields=["organization", "purchase"], name="purchase_re_organiz_5c6366_idx"),
        ),
        migrations.AddIndex(
            model_name="purchasereturn",
            index=models.Index(fields=["organization", "status"], name="purchase_re_organiz_6d7477_idx"),
        ),
        migrations.AddConstraint(
            model_name="purchasereturn",
            constraint=models.UniqueConstraint(fields=("organization", "return_number"), name="uniq_purchase_return_number_per_org"),
        ),
        migrations.AddIndex(
            model_name="purchasereturnitem",
            index=models.Index(fields=["organization", "purchase_return"], name="purchase_re_organiz_7e8588_idx"),
        ),
        migrations.AddIndex(
            model_name="purchasereturnitem",
            index=models.Index(fields=["organization", "purchase_item"], name="purchase_re_organiz_8f9699_idx"),
        ),
        migrations.AddIndex(
            model_name="purchasepayment",
            index=models.Index(fields=["organization", "purchase"], name="purchase_pa_organiz_9007aa_idx"),
        ),
        migrations.AddIndex(
            model_name="purchasepayment",
            index=models.Index(fields=["organization", "payment_date"], name="purchase_pa_organiz_a118bb_idx"),
        ),
        migrations.AddIndex(
            model_name="supplierbill",
            index=models.Index(fields=["organization", "purchase"], name="purchase_su_organiz_b229cc_idx"),
        ),
        migrations.AddIndex(
            model_name="supplierbill",
            index=models.Index(fields=["organization", "is_active"], name="purchase_su_organiz_c33add_idx"),
        ),
    ]
