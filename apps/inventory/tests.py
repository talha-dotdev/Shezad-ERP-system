"""
Tests for the Unit-of-Measurement measurement-family fix — an Item has a
FIXED measurement family (WEIGHT/VOLUME/LENGTH/COUNT/OTHER); a
Purchase/Sale line for that item may use any unit in the same family
(auto-converted to the item's own base unit), but never a unit from a
different family.

Covers the fix brief's TEST 1-10 directly, plus API-level rejection
(TEST 7/8) and the Owner-verification gate on changing an existing
item's unit/family once it has transaction history.

Run with:
    python manage.py test apps.inventory
"""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.permissions import OWNER_ACTION_HEADER, issue_owner_action_token
from apps.core.models import Organization, Warehouse
from apps.inventory import services as inventory_services
from apps.inventory.models import Item, Stock
from apps.inventory.serializers import ItemDetailSerializer
from apps.suppliers.models import Supplier
from apps.purchases.models import PurchaseOrder, PurchaseItem
from apps.purchases import services as purchase_services
from apps.customers.models import Customer
from apps.sales.models import SalesOrder, SalesItem
from apps.sales import services as sales_services


def _make_org(name="Test Org"):
    return Organization.objects.create(name=name)


def _make_user(org, is_superuser=True):
    return User.objects.create_user(
        phone="03000000001", organization=org, password="testpass123",
        full_name="Test User", is_superuser=is_superuser,
    )


class UnitFamilyConversionTests(TestCase):
    """Pure conversion-math tests against apps.inventory.services,
    independent of Purchases/Sales — TEST 1-6, 9, 10 from the brief."""

    def setUp(self):
        self.org = _make_org()
        self.warehouse = Warehouse.objects.get(organization=self.org, is_main=True)

    def test_weight_item_units(self):
        copper = Item.objects.create(
            organization=self.org, name="Copper", unit=Item.UNIT_KG,
            measurement_family=Item.FAMILY_WEIGHT, selling_price=Decimal("200"),
        )
        # TEST 9 — decimal ton
        self.assertEqual(inventory_services.convert_to_item_unit(copper, Decimal("0.5"), Item.UNIT_TON), Decimal("500"))
        # GRAM -> KG (new unit added by this fix)
        self.assertEqual(inventory_services.convert_to_item_unit(copper, Decimal("5000"), Item.UNIT_GRAM), Decimal("5"))
        # KG -> KG (no-op)
        self.assertEqual(inventory_services.convert_to_item_unit(copper, Decimal("10"), Item.UNIT_KG), Decimal("10"))

    def test_volume_item_units(self):
        # TEST 5 — VOLUME
        oil = Item.objects.create(
            organization=self.org, name="Oil", unit=Item.UNIT_LITRE,
            measurement_family=Item.FAMILY_VOLUME, selling_price=Decimal("50"),
        )
        self.assertEqual(inventory_services.convert_to_item_unit(oil, Decimal("2000"), Item.UNIT_MILLILITRE), Decimal("2"))
        with self.assertRaises(ValidationError):
            inventory_services.convert_to_item_unit(oil, Decimal("1"), Item.UNIT_KG)

    def test_length_item_units(self):
        # TEST 6 — LENGTH
        cable = Item.objects.create(
            organization=self.org, name="Cable", unit=Item.UNIT_METER,
            measurement_family=Item.FAMILY_LENGTH, selling_price=Decimal("30"),
        )
        self.assertEqual(inventory_services.convert_to_item_unit(cable, Decimal("500"), Item.UNIT_CENTIMETRE), Decimal("5"))
        with self.assertRaises(ValidationError):
            inventory_services.convert_to_item_unit(cable, Decimal("1"), Item.UNIT_LITRE)

    def test_price_conversion_from_base_unit(self):
        """Pre-handover fix (unit-aware pricing). The reverse direction
        from convert_price_to_item_unit — a price already in the item's
        own base unit, converted to an equivalent price in some other
        compatible unit. Exact numbers from the fix brief's own
        worked examples."""
        copper = Item.objects.create(
            organization=self.org, name="Copper", unit=Item.UNIT_KG,
            measurement_family=Item.FAMILY_WEIGHT, selling_price=Decimal("150"),
        )
        self.assertEqual(
            inventory_services.convert_price_from_item_unit(copper, Decimal("120"), Item.UNIT_GRAM),
            Decimal("0.120"),
        )
        self.assertEqual(
            inventory_services.convert_price_from_item_unit(copper, Decimal("120"), Item.UNIT_TON),
            Decimal("120000"),
        )
        # Precision must not be lost — 120.15 has a non-terminating-at-2dp
        # gram-equivalent (0.12015), which must come out exact.
        self.assertEqual(
            inventory_services.convert_price_from_item_unit(copper, Decimal("120.15"), Item.UNIT_GRAM),
            Decimal("0.12015"),
        )
        self.assertEqual(
            inventory_services.convert_price_from_item_unit(copper, Decimal("120.15"), Item.UNIT_TON),
            Decimal("120150.00"),
        )

    def test_price_conversion_round_trips_to_the_same_value(self):
        """convert_price_to_item_unit and convert_price_from_item_unit
        must be exact inverses of each other for any compatible unit
        pair — converting a price out to GRAM and back to KG must land
        on exactly the original number, not an approximation."""
        copper = Item.objects.create(
            organization=self.org, name="Copper", unit=Item.UNIT_KG,
            measurement_family=Item.FAMILY_WEIGHT, selling_price=Decimal("150"),
        )
        original = Decimal("120.15")
        gram_price = inventory_services.convert_price_from_item_unit(copper, original, Item.UNIT_GRAM)
        back_to_kg = inventory_services.convert_price_to_item_unit(copper, gram_price, Item.UNIT_GRAM)
        self.assertEqual(back_to_kg, original)

    def test_cross_family_conversion_is_rejected(self):
        copper = Item.objects.create(
            organization=self.org, name="Copper", unit=Item.UNIT_KG,
            measurement_family=Item.FAMILY_WEIGHT, selling_price=Decimal("200"),
        )
        with self.assertRaises(ValidationError):
            inventory_services.convert_to_item_unit(copper, Decimal("1"), Item.UNIT_LITRE)

    def test_compatible_units_for_unit(self):
        self.assertEqual(
            set(Item.compatible_units_for_unit(Item.UNIT_KG)),
            {Item.UNIT_KG, Item.UNIT_TON, Item.UNIT_GRAM},
        )
        self.assertEqual(
            set(Item.compatible_units_for_unit(Item.UNIT_LITRE)),
            {Item.UNIT_LITRE, Item.UNIT_MILLILITRE},
        )
        self.assertEqual(
            set(Item.compatible_units_for_unit(Item.UNIT_METER)),
            {Item.UNIT_METER, Item.UNIT_CENTIMETRE, Item.UNIT_KILOMETRE},
        )
        # OTHER family (box/bag) — singleton, no conversion partner.
        self.assertEqual(set(Item.compatible_units_for_unit(Item.UNIT_BOX)), {Item.UNIT_BOX})


class UnitFamilyEndToEndTests(TestCase):
    """Full Purchase -> Inventory -> Sale flow using the new families,
    exercising real quantities/costs, not just the conversion function
    in isolation."""

    def setUp(self):
        self.org = _make_org()
        self.warehouse = Warehouse.objects.get(organization=self.org, is_main=True)
        self.supplier = Supplier.objects.create(organization=self.org, company_name="Acme Metals", mobile_primary="03001234567")
        self.customer = Customer.objects.create(organization=self.org, name="Test Customer", credit_limit=0)
        self.user = _make_user(self.org)

    def test_1_weight_purchase_in_ton(self):
        copper = Item.objects.create(
            organization=self.org, name="Copper", unit=Item.UNIT_KG,
            measurement_family=Item.FAMILY_WEIGHT, selling_price=Decimal("200"),
        )
        purchase = PurchaseOrder.objects.create(organization=self.org, supplier=self.supplier, warehouse=self.warehouse, created_by=self.user)
        purchase_item = PurchaseItem.objects.create(
            organization=self.org, purchase=purchase, item=copper, unit=Item.UNIT_TON,
            quantity=Decimal("2"), rate=Decimal("100000"),
        )
        purchase_services.recalculate_purchase_totals(purchase)
        purchase_services.change_purchase_status(purchase=purchase, new_status=PurchaseOrder.ORDERED, user=self.user)
        purchase_services.create_goods_receipt(
            purchase=purchase, lines=[{"purchase_item": purchase_item, "received_quantity": Decimal("2")}], user=self.user,
        )
        stock = Stock.objects.get(organization=self.org, item=copper, warehouse=self.warehouse)
        self.assertEqual(stock.quantity, Decimal("2000.00"))
        return copper, stock

    def test_2_and_3_weight_sale_in_kg_and_ton(self):
        """TEST 2 and TEST 3 chained against the same stock (2000 KG ->
        sell 500 KG -> 1500 KG -> sell 1 TON (1000 KG) -> 500 KG) rather
        than each starting fresh from 2000 KG as in the brief's
        independent examples — the arithmetic below reflects the
        chained starting point at each step, not the brief's literal
        numbers, but exercises the identical conversion behavior."""
        copper, stock = self.test_1_weight_purchase_in_ton()

        # TEST 2 — sale in KG
        sale = SalesOrder.objects.create(organization=self.org, customer=self.customer, warehouse=self.warehouse, created_by=self.user)
        item1 = SalesItem.objects.create(
            organization=self.org, sale=sale, item=copper, unit=Item.UNIT_KG,
            quantity_ordered=Decimal("500"), rate=Decimal("250"), line_total=Decimal("125000"),
        )
        sales_services.confirm_sale(sale=sale, user=self.user)
        sales_services.record_delivery(sale=sale, warehouse=self.warehouse, line_items=[{"sales_item": item1, "quantity": Decimal("500")}], user=self.user)
        stock.refresh_from_db()
        self.assertEqual(stock.quantity, Decimal("1500.00"))

        # TEST 3 — sale in TON
        sale2 = SalesOrder.objects.create(organization=self.org, customer=self.customer, warehouse=self.warehouse, created_by=self.user)
        item2 = SalesItem.objects.create(
            organization=self.org, sale=sale2, item=copper, unit=Item.UNIT_TON,
            quantity_ordered=Decimal("1"), rate=Decimal("250000"), line_total=Decimal("250000"),
        )
        sales_services.confirm_sale(sale=sale2, user=self.user)
        sales_services.record_delivery(sale=sale2, warehouse=self.warehouse, line_items=[{"sales_item": item2, "quantity": Decimal("1")}], user=self.user)
        stock.refresh_from_db()
        self.assertEqual(stock.quantity, Decimal("500.00"))

    def test_4_purchase_in_kg_sale_in_ton(self):
        copper = Item.objects.create(
            organization=self.org, name="Copper", unit=Item.UNIT_KG,
            measurement_family=Item.FAMILY_WEIGHT, selling_price=Decimal("200"),
        )
        purchase = PurchaseOrder.objects.create(organization=self.org, supplier=self.supplier, warehouse=self.warehouse, created_by=self.user)
        purchase_item = PurchaseItem.objects.create(
            organization=self.org, purchase=purchase, item=copper, unit=Item.UNIT_KG,
            quantity=Decimal("10000"), rate=Decimal("100"),
        )
        purchase_services.recalculate_purchase_totals(purchase)
        purchase_services.change_purchase_status(purchase=purchase, new_status=PurchaseOrder.ORDERED, user=self.user)
        purchase_services.create_goods_receipt(
            purchase=purchase, lines=[{"purchase_item": purchase_item, "received_quantity": Decimal("10000")}], user=self.user,
        )
        stock = Stock.objects.get(organization=self.org, item=copper, warehouse=self.warehouse)
        self.assertEqual(stock.quantity, Decimal("10000.00"))

        sale = SalesOrder.objects.create(organization=self.org, customer=self.customer, warehouse=self.warehouse, created_by=self.user)
        sales_item = SalesItem.objects.create(
            organization=self.org, sale=sale, item=copper, unit=Item.UNIT_TON,
            quantity_ordered=Decimal("2"), rate=Decimal("150000"), line_total=Decimal("300000"),
        )
        sales_services.confirm_sale(sale=sale, user=self.user)
        sales_services.record_delivery(sale=sale, warehouse=self.warehouse, line_items=[{"sales_item": sales_item, "quantity": Decimal("2")}], user=self.user)
        stock.refresh_from_db()
        self.assertEqual(stock.quantity, Decimal("8000.00"))

    def test_sale_test_case_500_gram_cost_basis(self):
        """Fix brief's own "SALE TEST": Inventory 1,000 KG at cost
        Rs 120.15/KG, sell 500 GRAM. Expected: base quantity 0.5 KG,
        inventory cost basis Rs 60.075 (full precision — this is a
        display-only preview, never stored/used for COGS, since that's
        Profit & Loss and explicitly out of scope here)."""
        copper = Item.objects.create(
            organization=self.org, name="Copper", unit=Item.UNIT_KG,
            measurement_family=Item.FAMILY_WEIGHT, selling_price=Decimal("150"),
        )
        purchase = PurchaseOrder.objects.create(organization=self.org, supplier=self.supplier, warehouse=self.warehouse, created_by=self.user)
        purchase_item = PurchaseItem.objects.create(
            organization=self.org, purchase=purchase, item=copper, unit=Item.UNIT_KG,
            quantity=Decimal("1000"), rate=Decimal("120.15"),
        )
        purchase_services.recalculate_purchase_totals(purchase)
        purchase_services.change_purchase_status(purchase=purchase, new_status=PurchaseOrder.ORDERED, user=self.user)
        purchase_services.create_goods_receipt(
            purchase=purchase, lines=[{"purchase_item": purchase_item, "received_quantity": Decimal("1000")}], user=self.user,
        )
        stock = Stock.objects.get(organization=self.org, item=copper, warehouse=self.warehouse)
        self.assertEqual(stock.average_cost, Decimal("120.150000"))

        base_quantity = inventory_services.convert_to_item_unit(copper, Decimal("500"), Item.UNIT_GRAM)
        self.assertEqual(base_quantity, Decimal("0.5"))
        cost_basis = base_quantity * stock.average_cost
        self.assertEqual(cost_basis, Decimal("60.0750000"))

    def test_selling_price_test_case_ton_sale(self):
        """Fix brief's "TON SALE" test: selling price Rs 100,000/TON,
        sale of 2 KG. Expected: equivalent Rs 100/KG, sale total
        Rs 200 — the SELLING price conversion, independent of and never
        confused with the inventory cost basis above."""
        copper = Item.objects.create(
            organization=self.org, name="Copper", unit=Item.UNIT_KG,
            measurement_family=Item.FAMILY_WEIGHT, selling_price=Decimal("150"),
        )
        equivalent_price_per_kg = inventory_services.convert_price_to_item_unit(copper, Decimal("100000"), Item.UNIT_TON)
        self.assertEqual(equivalent_price_per_kg, Decimal("100"))
        sale_total = equivalent_price_per_kg * Decimal("2")
        self.assertEqual(sale_total, Decimal("200"))

    def test_10_exact_final_stock_boundary(self):
        copper = Item.objects.create(
            organization=self.org, name="Copper", unit=Item.UNIT_KG,
            measurement_family=Item.FAMILY_WEIGHT, selling_price=Decimal("200"),
        )
        purchase = PurchaseOrder.objects.create(organization=self.org, supplier=self.supplier, warehouse=self.warehouse, created_by=self.user)
        purchase_item = PurchaseItem.objects.create(
            organization=self.org, purchase=purchase, item=copper, unit=Item.UNIT_KG,
            quantity=Decimal("1"), rate=Decimal("100"),
        )
        purchase_services.recalculate_purchase_totals(purchase)
        purchase_services.change_purchase_status(purchase=purchase, new_status=PurchaseOrder.ORDERED, user=self.user)
        purchase_services.create_goods_receipt(
            purchase=purchase, lines=[{"purchase_item": purchase_item, "received_quantity": Decimal("1")}], user=self.user,
        )
        stock = Stock.objects.get(organization=self.org, item=copper, warehouse=self.warehouse)
        self.assertEqual(stock.quantity, Decimal("1.00"))

        sale = SalesOrder.objects.create(organization=self.org, customer=self.customer, warehouse=self.warehouse, created_by=self.user)
        sales_item = SalesItem.objects.create(
            organization=self.org, sale=sale, item=copper, unit=Item.UNIT_KG,
            quantity_ordered=Decimal("1"), rate=Decimal("150"), line_total=Decimal("150"),
        )
        sales_services.confirm_sale(sale=sale, user=self.user)  # must NOT be rejected
        sales_services.record_delivery(sale=sale, warehouse=self.warehouse, line_items=[{"sales_item": sales_item, "quantity": Decimal("1")}], user=self.user)
        stock.refresh_from_db()
        self.assertEqual(stock.quantity, Decimal("0.00"))


class UnitFamilyApiRejectionTests(TestCase):
    """TEST 7/8 — the backend must reject an incompatible unit at the
    API layer (not only deep inside a service function), for both
    Purchases and Sales."""

    def setUp(self):
        self.org = _make_org()
        self.warehouse = Warehouse.objects.get(organization=self.org, is_main=True)
        self.supplier = Supplier.objects.create(organization=self.org, company_name="Acme Metals", mobile_primary="03001234567")
        self.customer = Customer.objects.create(organization=self.org, name="Test Customer", credit_limit=0)
        self.user = _make_user(self.org)
        self.client = APIClient()
        self.client.force_authenticate(self.user)

        self.oil = Item.objects.create(
            organization=self.org, name="Oil", unit=Item.UNIT_LITRE,
            measurement_family=Item.FAMILY_VOLUME, selling_price=Decimal("50"),
        )
        self.cable = Item.objects.create(
            organization=self.org, name="Cable", unit=Item.UNIT_METER,
            measurement_family=Item.FAMILY_LENGTH, selling_price=Decimal("30"),
        )

    def test_7_oil_plus_kg_purchase_rejected(self):
        response = self.client.post(
            "/api/v1/purchases/purchases/",
            {
                "supplier": str(self.supplier.id),
                "warehouse": str(self.warehouse.id),
                "items": [{"item": str(self.oil.id), "unit": Item.UNIT_KG, "quantity": "1", "rate": "50"}],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_8_cable_plus_litre_sale_rejected(self):
        response = self.client.post(
            "/api/v1/sales/orders/",
            {
                "customer": str(self.customer.id),
                "warehouse": str(self.warehouse.id),
                "items": [{"item": str(self.cable.id), "unit": Item.UNIT_LITRE, "quantity_ordered": "1", "rate": "30"}],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)


class ItemUnitChangeProtectionTests(TestCase):
    """Module brief's 'ITEM EDITING' section — changing unit/
    measurement_family on an item that already has transaction history
    requires Owner verification; an item with NO history can still be
    freely corrected before anything depends on its unit."""

    def setUp(self):
        self.org = _make_org()
        self.warehouse = Warehouse.objects.get(organization=self.org, is_main=True)
        self.user = _make_user(self.org)

    def _serializer_context(self, extra_headers=None):
        factory_request = type("R", (), {"user": self.user, "META": extra_headers or {}})()
        return {"request": factory_request}

    def test_unit_change_blocked_without_owner_verification_once_stock_exists(self):
        from apps.accounts.permissions import OwnerVerificationRequired

        item = Item.objects.create(
            organization=self.org, name="Copper", unit=Item.UNIT_KG,
            measurement_family=Item.FAMILY_WEIGHT, selling_price=Decimal("200"),
        )
        Stock.objects.create(organization=self.org, item=item, warehouse=self.warehouse, quantity=Decimal("10"))
        self.assertTrue(item.has_transaction_history())

        serializer = ItemDetailSerializer(
            instance=item, data={"unit": Item.UNIT_TON}, partial=True,
            context=self._serializer_context(),
        )
        # Pre-handover fix reuses the ERP's existing Owner-OTP mechanism
        # (apps.accounts.permissions.require_owner_verification), which
        # signals "not verified" by RAISING OwnerVerificationRequired (a
        # PermissionDenied subclass) rather than returning a normal
        # is_valid()==False — identical to how every other Owner-OTP
        # call site in this codebase behaves (e.g. a below-cost sale
        # confirm). DRF's exception handler turns this into a 403 at the
        # view layer; at the serializer-unit-test level, it's a raised
        # exception.
        with self.assertRaises(OwnerVerificationRequired):
            serializer.is_valid()

    def test_unit_change_allowed_with_valid_owner_verification_token(self):
        item = Item.objects.create(
            organization=self.org, name="Copper", unit=Item.UNIT_KG,
            measurement_family=Item.FAMILY_WEIGHT, selling_price=Decimal("200"),
        )
        Stock.objects.create(organization=self.org, item=item, warehouse=self.warehouse, quantity=Decimal("10"))

        token = issue_owner_action_token(self.user, "item_unit_change", item.id)
        serializer = ItemDetailSerializer(
            instance=item, data={"unit": Item.UNIT_TON}, partial=True,
            context=self._serializer_context({OWNER_ACTION_HEADER: token}),
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_unit_change_freely_allowed_with_no_transaction_history(self):
        item = Item.objects.create(
            organization=self.org, name="Copper", unit=Item.UNIT_KG,
            measurement_family=Item.FAMILY_WEIGHT, selling_price=Decimal("200"),
        )
        self.assertFalse(item.has_transaction_history())
        serializer = ItemDetailSerializer(
            instance=item, data={"unit": Item.UNIT_TON}, partial=True,
            context=self._serializer_context(),
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_unit_must_belong_to_declared_family(self):
        serializer = ItemDetailSerializer(
            data={
                "name": "Oil", "unit": Item.UNIT_KG, "measurement_family": Item.FAMILY_VOLUME,
                "selling_price": "50",
            },
            context=self._serializer_context(),
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn("unit", serializer.errors)
