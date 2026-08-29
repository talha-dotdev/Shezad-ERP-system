from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.db.models import IntegerField
from django.db.models.functions import Cast, Substr
from django.utils.translation import gettext_lazy as _

from apps.core.models import OrganizationScopedModel, SoftDeleteModel, TimeStampedModel, UUIDModel

ITEM_CODE_PREFIX = "ITM-"


def _next_item_code(organization_id):
    """
    Next sequential item_code for an organization, e.g. "ITM-0001".

    Mirrors apps.suppliers.models._next_supplier_code /
    apps.customers.models._next_customer_code exactly — same
    select_for_update-inside-atomic-transaction approach and the same
    reasoning for ordering by the cast numeric suffix rather than the raw
    string (past 4 digits, "ITM-10000" would otherwise sort before
    "ITM-9999" as plain text).
    """
    last_number = (
        Item.objects.select_for_update()
        .filter(organization_id=organization_id, item_code__startswith=ITEM_CODE_PREFIX)
        .annotate(
            code_number=Cast(Substr("item_code", len(ITEM_CODE_PREFIX) + 1), IntegerField())
        )
        .order_by("-code_number")
        .values_list("code_number", flat=True)
        .first()
    )
    next_number = (last_number or 0) + 1
    return f"{ITEM_CODE_PREFIX}{next_number:04d}"


class Item(UUIDModel, TimeStampedModel, OrganizationScopedModel, SoftDeleteModel):
    """
    Product/material master record (Inventory Phase 1).

    Deliberately reuses apps.suppliers.MaterialCategory for `category`
    instead of introducing a second category tree — that model already
    exists specifically to serve as "the foundation for Inventory Items"
    (see its docstring). Reuses apps.core.Warehouse for warehouse-aware
    stock (via the Stock model below) rather than redefining Warehouse.

    Stock quantity itself is NOT stored on Item — it lives on Stock
    (one row per item/warehouse pair) so an item can have different
    quantities at different warehouses. Phase 2 (Stock Movements) will
    add the controlled-operations layer (Receipt/Issue/Adjustment/
    Transfer) that is the only path allowed to change Stock.quantity;
    Phase 1 intentionally allows an authorized user to set opening stock
    directly on a per-warehouse basis via the Stock endpoints, since
    there is no movement history to preserve yet.
    """

    UNIT_PCS = "pcs"
    UNIT_KG = "kg"
    UNIT_TON = "ton"
    UNIT_GRAM = "gram"
    UNIT_LITRE = "litre"
    UNIT_MILLILITRE = "millilitre"
    UNIT_METER = "meter"
    UNIT_CENTIMETRE = "centimetre"
    UNIT_KILOMETRE = "kilometre"
    UNIT_BOX = "box"
    UNIT_BAG = "bag"
    UNIT_CHOICES = [
        (UNIT_PCS, "Pieces"),
        (UNIT_KG, "Kilogram"),
        (UNIT_TON, "Ton"),
        (UNIT_GRAM, "Gram"),
        (UNIT_LITRE, "Litre"),
        (UNIT_MILLILITRE, "Millilitre"),
        (UNIT_METER, "Meter"),
        (UNIT_CENTIMETRE, "Centimetre"),
        (UNIT_KILOMETRE, "Kilometre"),
        (UNIT_BOX, "Box"),
        (UNIT_BAG, "Bag"),
    ]

    # Pre-handover fix — Unit-of-Measurement families.
    #
    # An Item's measurement FAMILY is fixed once set (see
    # ItemDetailSerializer.validate — changing it once the item has any
    # stock/purchase/sale history requires Owner verification, same as
    # any other "this could corrupt inventory" change). The family
    # determines which OTHER units a Purchase/Sale line for this item is
    # allowed to use — never units from a different family (an item
    # measured by WEIGHT can move between KG/TON/GRAM, but never
    # suddenly become LITRE or METER).
    #
    # `unit` (above) remains the item's own fixed BASE/canonical unit —
    # unchanged concept from before this fix, and still exactly what
    # Stock.quantity/Stock.average_cost are denominated in for this item
    # — but it must now belong to `measurement_family`'s unit set.
    # WEIGHT/VOLUME/LENGTH/COUNT are real, multi-unit families with
    # defined conversion factors (UNIT_CONVERSION_FACTORS below); OTHER
    # covers BOX/BAG, which have no fixed, universal conversion to
    # anything else (a "box" isn't a fixed physical quantity across
    # different items) — an OTHER-family item can only transact in its
    # own single `unit`, exactly like every unit already behaved before
    # this fix (nothing changes in practice for Box/Bag items).
    FAMILY_WEIGHT = "weight"
    FAMILY_VOLUME = "volume"
    FAMILY_LENGTH = "length"
    FAMILY_COUNT = "count"
    FAMILY_OTHER = "other"
    MEASUREMENT_FAMILY_CHOICES = [
        (FAMILY_WEIGHT, "Weight"),
        (FAMILY_VOLUME, "Volume"),
        (FAMILY_LENGTH, "Length"),
        (FAMILY_COUNT, "Count"),
        (FAMILY_OTHER, "Other"),
    ]

    # Single source of truth for which unit belongs to which family, and
    # each unit's conversion factor relative to its family's fixed
    # reference point (KG for weight, LITRE for volume, METER for
    # length, PCS for count; OTHER units are their own singleton family
    # each, factor 1, since there's nothing to convert them to/from).
    # apps.inventory.services.convert_to_item_unit/
    # convert_price_to_item_unit are the only things that should read
    # this table for actual conversion math; everything else that needs
    # "what family is this unit in" or "what units can this item use"
    # should go through the helpers below rather than re-deriving it.
    UNIT_CONVERSION_FACTORS = {
        UNIT_KG: (FAMILY_WEIGHT, Decimal("1")),
        UNIT_TON: (FAMILY_WEIGHT, Decimal("1000")),
        UNIT_GRAM: (FAMILY_WEIGHT, Decimal("0.001")),
        UNIT_LITRE: (FAMILY_VOLUME, Decimal("1")),
        UNIT_MILLILITRE: (FAMILY_VOLUME, Decimal("0.001")),
        UNIT_METER: (FAMILY_LENGTH, Decimal("1")),
        UNIT_CENTIMETRE: (FAMILY_LENGTH, Decimal("0.01")),
        UNIT_KILOMETRE: (FAMILY_LENGTH, Decimal("1000")),
        UNIT_PCS: (FAMILY_COUNT, Decimal("1")),
        UNIT_BOX: (FAMILY_OTHER, Decimal("1")),
        UNIT_BAG: (FAMILY_OTHER, Decimal("1")),
    }

    @classmethod
    def units_for_family(cls, family):
        """All unit values belonging to `family` — e.g.
        units_for_family(FAMILY_WEIGHT) == ["kg", "ton", "gram"]. OTHER
        is deliberately excluded here since it isn't really one shared
        family (box and bag aren't compatible with each other) — see
        compatible_units_for_unit below for the right way to ask "what
        can THIS item's unit be changed to."""
        return [unit for unit, (fam, _factor) in cls.UNIT_CONVERSION_FACTORS.items() if fam == family]

    @classmethod
    def compatible_units_for_unit(cls, unit):
        """All unit values a transaction against an item whose OWN unit
        is `unit` may use — same family, and for FAMILY_OTHER (box/bag),
        just that exact unit itself (see FAMILY_OTHER's docstring
        above)."""
        family, _factor = cls.UNIT_CONVERSION_FACTORS.get(unit, (None, None))
        if family is None or family == cls.FAMILY_OTHER:
            return [unit]
        return cls.units_for_family(family)

    item_code = models.CharField(
        max_length=20,
        blank=True,
        help_text=_("Auto-generated unique identifier (e.g., ITM-0001)"),
    )
    name = models.CharField(max_length=255, help_text=_("Item/product name"))
    description = models.TextField(blank=True, help_text=_("Additional item details"))
    category = models.ForeignKey(
        "suppliers.MaterialCategory",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inventory_items",
        help_text=_("Material category this item belongs to"),
    )
    unit = models.CharField(
        max_length=20,
        choices=UNIT_CHOICES,
        default=UNIT_PCS,
        help_text=_("Unit of measurement used for stock quantities — must belong to measurement_family"),
    )
    measurement_family = models.CharField(
        max_length=20,
        choices=MEASUREMENT_FAMILY_CHOICES,
        default=FAMILY_COUNT,
        help_text=_(
            "Fixed measurement family (Weight/Volume/Length/Count/Other) — determines which "
            "OTHER units Purchase/Sale lines for this item may use. Changing this on an item "
            "that already has stock or transactions requires Owner verification (see "
            "ItemDetailSerializer.validate)."
        ),
    )
    barcode = models.CharField(max_length=64, blank=True, help_text=_("Optional barcode/SKU value"))
    purchase_price = models.DecimalField(
        max_digits=16,
        decimal_places=6,
        default=0,
        validators=[MinValueValidator(0)],
        help_text=_(
            "Default cost price used when receiving stock. Pre-handover fix "
            "(unit-aware pricing / precision): stored to 6 decimal places, not 2 — this "
            "is a derived per-base-unit cost basis (set from a purchase's converted, "
            "landed unit cost), and rounding it to whole cents immediately would lose "
            "exactly the precision a GRAM/ML/CM-equivalent price needs to be exact. "
            "Round only for display (frontend formatUnitPrice), never here."
        ),
    )
    selling_price = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
        help_text=_("Default selling price"),
    )
    minimum_stock_level = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
        help_text=_("Below this quantity (org-wide, across warehouses) the item is Low Stock"),
    )
    maximum_stock_level = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
        help_text=_("Optional ceiling used to flag Over Stock"),
    )
    reorder_level = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
        help_text=_("Quantity at which a reorder should be triggered"),
    )
    is_active = models.BooleanField(
        default=True, help_text=_("Inactive items are hidden from new transactions")
    )
    created_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_inventory_items",
        help_text=_("User who created this item"),
    )

    class Meta:
        db_table = "inventory_items"
        ordering = ["-created_at"]
        verbose_name = _("Item")
        verbose_name_plural = _("Items")
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "item_code"], name="uniq_item_code_per_org"
            ),
        ]
        indexes = [
            models.Index(fields=["organization", "is_active"]),
            models.Index(fields=["organization", "name"]),
            models.Index(fields=["organization", "category"]),
            models.Index(fields=["barcode"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.item_code})"

    def has_transaction_history(self):
        """
        True if changing this item's unit/measurement_family could
        corrupt already-recorded numbers — any nonzero stock, any stock
        movement ever, or any purchase/sale line ever written against
        it. Used by ItemDetailSerializer.validate to require Owner
        verification before allowing such a change (module brief —
        "changing the measurement family of an item that already has
        stock/transactions could corrupt inventory").

        Deliberately checks StockMovement/PurchaseItem/SalesItem
        existence rather than only Stock.quantity != 0: an item that
        was stocked, fully sold out, and now sits at zero still has
        historical movements/valuations denominated in its current
        unit — those would be silently misinterpreted just the same as
        a nonzero balance would.
        """
        if self.stock_records.filter(quantity__gt=0).exists():
            return True
        if StockMovement.objects.filter(item=self).exists():
            return True
        if self.purchase_items.exists():
            return True
        if self.sales_items.exists():
            return True
        return False

    def save(self, *args, **kwargs):
        if not self.item_code:
            # Lock held for the whole transaction (generation + insert) so
            # two concurrent creates can't compute the same code — see
            # _next_item_code's docstring and Supplier.save()/Customer.save()
            # for the identical pattern this mirrors.
            with transaction.atomic():
                self.item_code = _next_item_code(self.organization_id)
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)


class Stock(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Quantity of a given Item at a given Warehouse (Inventory Phase 1).

    One row per (item, warehouse) pair. `reserved_quantity` exists now so
    the field/column doesn't need a schema change when Sales/Purchases
    start reserving stock later; nothing in Phase 1 writes to it yet.
    `available_quantity` is intentionally NOT a stored column — it is
    always `quantity - reserved_quantity`, exposed as a computed property
    (and as a read-only serializer field) so it can never drift out of
    sync with the two numbers it's derived from.

    Phase 2 update: `quantity` is now effectively read-only from the API
    layer — see StockSerializer, which no longer accepts writes to it.
    The only way to change it is through apps.inventory.services'
    controlled operations (receive_stock / issue_stock / adjust_stock /
    transfer_stock), each of which writes a StockMovement row in the
    same transaction as the quantity change, per the module plan's "no
    direct quantity edits without recording why" rule.
    """

    item = models.ForeignKey(
        "inventory.Item", on_delete=models.CASCADE, related_name="stock_records"
    )
    warehouse = models.ForeignKey(
        "core.Warehouse", on_delete=models.PROTECT, related_name="stock_records"
    )
    quantity = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
        help_text=_("Total quantity of this item physically at this warehouse"),
    )
    reserved_quantity = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
        help_text=_("Quantity earmarked against pending orders (not yet used in Phase 1)"),
    )
    average_cost = models.DecimalField(
        max_digits=16,
        decimal_places=6,
        default=0,
        validators=[MinValueValidator(0)],
        help_text=_(
            "Weighted-average unit cost at this warehouse, for valuation. Pre-handover "
            "fix (unit-aware pricing / precision): stored to 6 decimal places, not 2 — "
            "this is THE canonical cost basis every unit-equivalent price (GRAM, TON, "
            "ML, CM, ...) is derived from; rounding it to whole cents here would "
            "silently discard precision no later calculation could ever recover. Round "
            "only for display, never for storage."
        ),
    )

    class Meta:
        db_table = "inventory_stock"
        ordering = ["item__name"]
        verbose_name = _("Stock")
        verbose_name_plural = _("Stock")
        constraints = [
            models.UniqueConstraint(
                fields=["item", "warehouse"], name="uniq_stock_item_per_warehouse"
            ),
        ]
        indexes = [
            models.Index(fields=["organization", "warehouse"]),
            models.Index(fields=["organization", "item"]),
        ]

    def __str__(self):
        return f"{self.item.name} @ {self.warehouse.name}: {self.quantity}"

    @property
    def available_quantity(self):
        return self.quantity - self.reserved_quantity


class StockMovement(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Immutable ledger entry recording exactly one Stock.quantity change
    (Inventory Phase 2).

    Rows are created only by apps.inventory.services — never directly by
    a serializer/view — and are never updated or deleted once written
    (there is deliberately no soft-delete mixin here: a movement is a
    historical fact, not an editable record; a mistaken movement gets
    corrected by recording a new, opposite movement, the same way a
    accounting ledger works).

    `before_quantity`/`after_quantity` are captured at write time so the
    history reads correctly even if later movements change the item's
    current state — they are not recomputed from other rows.
    """

    RECEIPT = "RECEIPT"
    ISSUE = "ISSUE"
    ADJUSTMENT = "ADJUSTMENT"
    TRANSFER_IN = "TRANSFER_IN"
    TRANSFER_OUT = "TRANSFER_OUT"
    RETURN = "RETURN"
    MOVEMENT_TYPE_CHOICES = [
        (RECEIPT, "Receipt"),
        (ISSUE, "Issue"),
        (ADJUSTMENT, "Adjustment"),
        (TRANSFER_IN, "Transfer In"),
        (TRANSFER_OUT, "Transfer Out"),
        (RETURN, "Return"),
    ]

    item = models.ForeignKey(
        "inventory.Item", on_delete=models.PROTECT, related_name="stock_movements"
    )
    warehouse = models.ForeignKey(
        "core.Warehouse", on_delete=models.PROTECT, related_name="stock_movements"
    )
    movement_type = models.CharField(max_length=20, choices=MOVEMENT_TYPE_CHOICES)
    quantity = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        help_text=_("Signed change applied to Stock.quantity (positive for in, negative for out)"),
    )
    before_quantity = models.DecimalField(max_digits=14, decimal_places=2)
    after_quantity = models.DecimalField(max_digits=14, decimal_places=2)
    unit_cost = models.DecimalField(
        max_digits=16,
        decimal_places=6,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
        help_text=_(
            "Cost per unit for this movement (e.g. purchase cost on a Receipt). "
            "Pre-handover fix (unit-aware pricing / precision): 6 decimal places, "
            "matching Stock.average_cost — this is the historical record of the exact "
            "cost basis at the moment of the movement."
        ),
    )
    reference = models.CharField(
        max_length=100,
        blank=True,
        help_text=_("Optional external reference, e.g. a PO or invoice number"),
    )
    reason = models.CharField(max_length=255, blank=True, help_text=_("Why this movement happened"))
    related_movement = models.ForeignKey(
        "inventory.StockMovement",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="related_movements",
        help_text=_("For TRANSFER_IN/TRANSFER_OUT pairs — links each side to the other"),
    )
    created_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inventory_stock_movements",
    )

    class Meta:
        db_table = "inventory_stock_movements"
        ordering = ["-created_at"]
        verbose_name = _("Stock Movement")
        verbose_name_plural = _("Stock Movements")
        indexes = [
            models.Index(fields=["organization", "item"]),
            models.Index(fields=["organization", "warehouse"]),
            models.Index(fields=["organization", "movement_type"]),
            models.Index(fields=["organization", "created_at"]),
        ]

    def __str__(self):
        return f"{self.movement_type} {self.quantity} — {self.item.name} @ {self.warehouse.name}"


class StockTransfer(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Warehouse-to-warehouse transfer request/record (Inventory Phase 3).

    Distinct from StockMovement: a StockMovement is an immutable ledger
    fact ("this quantity moved, here's why"); a StockTransfer is the
    higher-level *request* that, once Completed, produces exactly one
    matching TRANSFER_OUT/TRANSFER_IN StockMovement pair (see
    apps.inventory.services.transfer_stock). A Draft or Pending transfer
    has NOT touched Stock.quantity yet — only Completing one does, and
    that step is atomic (module plan: "If the transfer fails halfway
    through, the database should not end up with inconsistent
    quantities").

    Status workflow (module plan):
        DRAFT -> PENDING -> COMPLETED
              \\-> CANCELLED      (from DRAFT or PENDING; terminal)
    COMPLETED is also terminal — a completed transfer is never edited;
    a mistake is corrected with a new, opposite transfer (same ledger
    philosophy as StockMovement).
    """

    DRAFT = "DRAFT"
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
    STATUS_CHOICES = [
        (DRAFT, "Draft"),
        (PENDING, "Pending"),
        (COMPLETED, "Completed"),
        (CANCELLED, "Cancelled"),
    ]

    item = models.ForeignKey(
        "inventory.Item", on_delete=models.PROTECT, related_name="stock_transfers"
    )
    source_warehouse = models.ForeignKey(
        "core.Warehouse", on_delete=models.PROTECT, related_name="outgoing_transfers"
    )
    destination_warehouse = models.ForeignKey(
        "core.Warehouse", on_delete=models.PROTECT, related_name="incoming_transfers"
    )
    quantity = models.DecimalField(max_digits=14, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=DRAFT)
    reference = models.CharField(max_length=100, blank=True)
    reason = models.CharField(max_length=255, blank=True)

    out_movement = models.ForeignKey(
        "inventory.StockMovement",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        help_text=_("Set only when status=COMPLETED"),
    )
    in_movement = models.ForeignKey(
        "inventory.StockMovement",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )

    created_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="created_stock_transfers",
    )
    completed_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="completed_stock_transfers",
    )
    completed_at = models.DateTimeField(null=True, blank=True)
    cancelled_by = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="cancelled_stock_transfers",
    )
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "inventory_stock_transfers"
        ordering = ["-created_at"]
        verbose_name = _("Stock Transfer")
        verbose_name_plural = _("Stock Transfers")
        constraints = [
            models.CheckConstraint(
                check=~models.Q(source_warehouse=models.F("destination_warehouse")),
                name="transfer_source_ne_destination",
            ),
        ]
        indexes = [
            models.Index(fields=["organization", "status"]),
            models.Index(fields=["organization", "item"]),
        ]

    def __str__(self):
        return f"Transfer {self.quantity} {self.item.name}: {self.source_warehouse} -> {self.destination_warehouse} ({self.status})"
