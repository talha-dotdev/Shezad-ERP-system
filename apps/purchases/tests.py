"""
Tests for the Purchases module (doc 1, section 19 — "Testing").

Covers the full business workflow end-to-end against the real service
layer (apps.purchases.services), plus API-level checks for the two
things that must never break regardless of how the internals evolve:
organization isolation and permission enforcement.

Run with:
    python manage.py test apps.purchases

NOTE: this file could not be executed in the sandbox that wrote it (no
network access to install Django there — see the chat for context).
Written carefully against the actual model/service signatures, but
please run it for real and report back anything that fails — that's
more valuable than me guessing further from a spec.
"""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import Permission, Role, RolePermission, User, UserRole
from apps.core.models import Organization, Warehouse
from apps.inventory.models import Item, Stock
from apps.purchases import services
from apps.purchases.models import PurchaseOrder, PurchaseReturn
from apps.sales.models import SalesOrder, SalesItem
from apps.sales import services as sales_services
from apps.suppliers.models import Supplier


def _make_org(name="Test Org"):
    return Organization.objects.create(name=name)


def _make_warehouse(org, name="Main Warehouse"):
    return Warehouse.objects.create(organization=org, name=name, is_main=True)


def _make_supplier(org, name="Acme Metals", status="active"):
    return Supplier.objects.create(
        organization=org, company_name=name, mobile_primary="03001234567", status=status
    )


def _make_item(org, name="Copper Wire"):
    return Item.objects.create(organization=org, name=name, unit=Item.UNIT_KG)


def _make_user(org, phone="03000000000", is_superuser=True):
    """is_superuser=True short-circuits has_permission_code() (see
    apps.accounts.models.User.has_permission_code) so workflow tests
    don't need to wire up Role/Permission rows just to exercise the
    business logic — permission enforcement itself is tested
    separately, with a deliberately non-superuser user, below."""
    return User.objects.create_user(
        phone=phone, organization=org, password="testpass123", full_name="Test User", is_superuser=is_superuser
    )


class PurchaseWorkflowTests(TestCase):
    """Exercises services.py directly — the full Supplier -> PO ->
    Receiving -> Inventory -> Payable -> Return pipeline."""

    def setUp(self):
        self.org = _make_org()
        self.warehouse = _make_warehouse(self.org)
        self.supplier = _make_supplier(self.org)
        self.item = _make_item(self.org)
        self.user = _make_user(self.org)

    def _create_purchase(self, quantity="100.00", rate="3200.00"):
        purchase = PurchaseOrder.objects.create(
            organization=self.org, supplier=self.supplier, warehouse=self.warehouse, created_by=self.user
        )
        from apps.purchases.models import PurchaseItem

        PurchaseItem.objects.create(
            organization=self.org, purchase=purchase, item=self.item, quantity=Decimal(quantity),
            unit=self.item.unit, rate=Decimal(rate),
        )
        services.recalculate_purchase_totals(purchase)
        purchase.refresh_from_db()
        return purchase

    def test_purchase_creation_does_not_touch_inventory(self):
        """Creating (even Draft->Ordered) a PurchaseOrder must never, by
        itself, move stock — inventory only changes via GoodsReceipt."""
        purchase = self._create_purchase()
        services.change_purchase_status(purchase=purchase, new_status=PurchaseOrder.ORDERED, user=self.user)
        self.assertFalse(Stock.objects.filter(organization=self.org, item=self.item).exists())

    def test_partial_then_full_receive_increases_inventory_and_recognizes_payable(self):
        purchase = self._create_purchase(quantity="100.00", rate="3200.00")
        services.change_purchase_status(purchase=purchase, new_status=PurchaseOrder.ORDERED, user=self.user)
        purchase_item = purchase.items.first()

        # First (partial) receipt: 80 of 100 kg.
        services.create_goods_receipt(
            purchase=purchase,
            lines=[{"purchase_item": purchase_item, "received_quantity": Decimal("80")}],
            user=self.user,
        )
        purchase.refresh_from_db()
        purchase_item.refresh_from_db()
        stock = Stock.objects.get(organization=self.org, item=self.item, warehouse=self.warehouse)
        self.assertEqual(stock.quantity, Decimal("80.00"))
        self.assertEqual(purchase_item.received_quantity, Decimal("80.00"))
        self.assertEqual(purchase.status, PurchaseOrder.PARTIALLY_RECEIVED)

        # Payable recognized in full on the FIRST receipt (see
        # services.py's flagged design decision), not proportionally.
        self.supplier.refresh_from_db()
        self.assertEqual(self.supplier.current_balance, purchase.grand_total)

        # Second (remaining) receipt: 20 of 100 kg.
        services.create_goods_receipt(
            purchase=purchase,
            lines=[{"purchase_item": purchase_item, "received_quantity": Decimal("20")}],
            user=self.user,
        )
        purchase.refresh_from_db()
        purchase_item.refresh_from_db()
        stock.refresh_from_db()
        self.assertEqual(stock.quantity, Decimal("100.00"))
        self.assertEqual(purchase_item.received_quantity, Decimal("100.00"))
        self.assertEqual(purchase.status, PurchaseOrder.RECEIVED)

        # Balance must NOT have been recognized a second time.
        self.supplier.refresh_from_db()
        self.assertEqual(self.supplier.current_balance, purchase.grand_total)

    def test_cannot_receive_more_than_pending_quantity(self):
        purchase = self._create_purchase(quantity="100.00")
        services.change_purchase_status(purchase=purchase, new_status=PurchaseOrder.ORDERED, user=self.user)
        purchase_item = purchase.items.first()
        with self.assertRaises(ValidationError):
            services.create_goods_receipt(
                purchase=purchase,
                lines=[{"purchase_item": purchase_item, "received_quantity": Decimal("150")}],
                user=self.user,
            )

    def test_cannot_receive_against_a_draft_purchase(self):
        purchase = self._create_purchase()
        purchase_item = purchase.items.first()
        with self.assertRaises(ValidationError):
            services.create_goods_receipt(
                purchase=purchase,
                lines=[{"purchase_item": purchase_item, "received_quantity": Decimal("10")}],
                user=self.user,
            )

    def test_purchase_return_decreases_inventory_and_adjusts_payable_without_touching_original_quantity(self):
        purchase = self._create_purchase(quantity="100.00", rate="3200.00")
        services.change_purchase_status(purchase=purchase, new_status=PurchaseOrder.ORDERED, user=self.user)
        purchase_item = purchase.items.first()
        services.create_goods_receipt(
            purchase=purchase,
            lines=[{"purchase_item": purchase_item, "received_quantity": Decimal("100")}],
            user=self.user,
        )
        purchase.refresh_from_db()
        self.supplier.refresh_from_db()
        balance_after_receipt = self.supplier.current_balance

        purchase_return = services.create_purchase_return(
            purchase=purchase,
            lines=[{"purchase_item": purchase_item, "returned_quantity": Decimal("20")}],
            reason="Quality issue",
            user=self.user,
        )
        self.assertEqual(purchase_return.status, PurchaseReturn.REQUESTED)

        # REQUESTED must have NO stock/balance effect yet.
        stock = Stock.objects.get(organization=self.org, item=self.item, warehouse=self.warehouse)
        self.assertEqual(stock.quantity, Decimal("100.00"))

        services.approve_purchase_return(purchase_return=purchase_return, user=self.user)
        services.process_purchase_return(purchase_return=purchase_return, user=self.user)

        stock.refresh_from_db()
        self.assertEqual(stock.quantity, Decimal("80.00"))

        purchase_item.refresh_from_db()
        self.assertEqual(purchase_item.returned_quantity, Decimal("20.00"))
        # The ORIGINAL purchased quantity must be untouched (auditability).
        self.assertEqual(purchase_item.quantity, Decimal("100.00"))

        self.supplier.refresh_from_db()
        self.assertEqual(
            self.supplier.current_balance, balance_after_receipt - purchase_return.total_return_amount
        )

    def test_cannot_return_more_than_received(self):
        purchase = self._create_purchase(quantity="100.00")
        services.change_purchase_status(purchase=purchase, new_status=PurchaseOrder.ORDERED, user=self.user)
        purchase_item = purchase.items.first()
        services.create_goods_receipt(
            purchase=purchase,
            lines=[{"purchase_item": purchase_item, "received_quantity": Decimal("30")}],
            user=self.user,
        )
        with self.assertRaises(ValidationError):
            services.create_purchase_return(
                purchase=purchase,
                lines=[{"purchase_item": purchase_item, "returned_quantity": Decimal("50")}],
                reason="Too many",
                user=self.user,
            )

    def test_cancel_after_partial_receipt_does_not_reverse_recognized_payable(self):
        purchase = self._create_purchase(quantity="100.00")
        services.change_purchase_status(purchase=purchase, new_status=PurchaseOrder.ORDERED, user=self.user)
        purchase_item = purchase.items.first()
        services.create_goods_receipt(
            purchase=purchase,
            lines=[{"purchase_item": purchase_item, "received_quantity": Decimal("40")}],
            user=self.user,
        )
        purchase.refresh_from_db()
        self.supplier.refresh_from_db()
        balance_before_cancel = self.supplier.current_balance

        services.change_purchase_status(purchase=purchase, new_status=PurchaseOrder.CANCELLED, user=self.user)

        self.supplier.refresh_from_db()
        self.assertEqual(self.supplier.current_balance, balance_before_cancel)

    def test_invalid_status_transition_rejected(self):
        purchase = self._create_purchase()
        with self.assertRaises(ValidationError):
            services.change_purchase_status(purchase=purchase, new_status=PurchaseOrder.COMPLETED, user=self.user)

    def test_payment_cannot_exceed_balance(self):
        purchase = self._create_purchase(quantity="10.00", rate="100.00")
        with self.assertRaises(ValidationError):
            services.record_purchase_payment(
                purchase=purchase, amount=Decimal("999999"), method="cash", user=self.user
            )

    def test_payment_reduces_balance_and_updates_payment_status(self):
        purchase = self._create_purchase(quantity="10.00", rate="100.00")  # grand_total = 1000
        services.record_purchase_payment(purchase=purchase, amount=Decimal("1000"), method="cash", user=self.user)
        purchase.refresh_from_db()
        self.assertEqual(purchase.amount_paid, Decimal("1000.00"))
        self.assertEqual(purchase.payment_status, PurchaseOrder.PAID)


class PurchaseUnitConversionTests(TestCase):
    """
    Pre-handover fix — "2 TON became 2 KG" bug. A PurchaseItem's own
    `unit` (module spec — user-editable per line, defaults to but need
    not match Item.unit) previously flowed straight into
    inventory.services.receive_stock()/return_stock_to_supplier() with
    no conversion, so a 2-TON purchase against a KG-stocked item was
    silently recorded as 2 KG. Covers the exact TEST 1-8 matrix from the
    fix brief, plus the return-side and Item.purchase_price instances of
    the same bug.

    NOTE ON WAREHOUSE SETUP: deliberately does NOT call
    apps.core.models.Warehouse.objects.create(...) itself (unlike this
    file's other test classes' _make_warehouse helper, which passes
    is_main=True and collides with apps.core.signals'
    create_default_main_warehouse — every Organization already gets
    exactly one is_main=True Warehouse auto-created on save, so a second
    one violates Warehouse's "one main warehouse per org"
    UniqueConstraint. That collision is pre-existing and unrelated to
    this fix; flagged separately rather than silently worked around
    everywhere). These tests simply use the auto-created warehouse.
    """

    def setUp(self):
        self.org = _make_org()
        self.warehouse = Warehouse.objects.get(organization=self.org, is_main=True)
        self.supplier = _make_supplier(self.org)
        self.user = _make_user(self.org)
        self.item = Item.objects.create(organization=self.org, name="Copper", unit=Item.UNIT_KG, selling_price=Decimal("200"))

    def _receive_ton_purchase(self, item, quantity_tons, rate_per_ton, transport=Decimal("0"), other=Decimal("0")):
        from apps.purchases.models import PurchaseItem

        purchase = PurchaseOrder.objects.create(
            organization=self.org, supplier=self.supplier, warehouse=self.warehouse, created_by=self.user,
            transport_charges=transport, other_charges=other,
        )
        purchase_item = PurchaseItem.objects.create(
            organization=self.org, purchase=purchase, item=item, unit=Item.UNIT_TON,
            quantity=Decimal(quantity_tons), rate=Decimal(rate_per_ton),
        )
        services.recalculate_purchase_totals(purchase)
        purchase_item.refresh_from_db()
        services.change_purchase_status(purchase=purchase, new_status=PurchaseOrder.ORDERED, user=self.user)
        services.create_goods_receipt(
            purchase=purchase,
            lines=[{"purchase_item": purchase_item, "received_quantity": Decimal(quantity_tons)}],
            user=self.user,
        )
        return purchase, purchase_item

    def test_1_two_tons_becomes_two_thousand_kg_not_two_kg(self):
        self._receive_ton_purchase(self.item, "2", "100000")
        stock = Stock.objects.get(organization=self.org, item=self.item, warehouse=self.warehouse)
        self.assertEqual(stock.quantity, Decimal("2000.00"))

    def test_2_decimal_half_ton_becomes_five_hundred_kg(self):
        self._receive_ton_purchase(self.item, "0.5", "100000")
        stock = Stock.objects.get(organization=self.org, item=self.item, warehouse=self.warehouse)
        self.assertEqual(stock.quantity, Decimal("500.00"))

    def test_3_existing_kg_purchases_still_work_unconverted(self):
        from apps.purchases.models import PurchaseItem

        purchase = PurchaseOrder.objects.create(
            organization=self.org, supplier=self.supplier, warehouse=self.warehouse, created_by=self.user
        )
        purchase_item = PurchaseItem.objects.create(
            organization=self.org, purchase=purchase, item=self.item, unit=Item.UNIT_KG,
            quantity=Decimal("10"), rate=Decimal("100"),
        )
        services.recalculate_purchase_totals(purchase)
        services.change_purchase_status(purchase=purchase, new_status=PurchaseOrder.ORDERED, user=self.user)
        services.create_goods_receipt(
            purchase=purchase, lines=[{"purchase_item": purchase_item, "received_quantity": Decimal("10")}],
            user=self.user,
        )
        stock = Stock.objects.get(organization=self.org, item=self.item, warehouse=self.warehouse)
        self.assertEqual(stock.quantity, Decimal("10.00"))

    def test_4_rate_per_ton_is_normalized_to_rate_per_kg(self):
        _purchase, purchase_item = self._receive_ton_purchase(self.item, "2", "100000")
        self.item.refresh_from_db()
        # Rs 100,000/ton with no transport/other charges == Rs 100/kg.
        self.assertEqual(self.item.purchase_price, Decimal("100.00"))

    def test_5_landed_cost_per_kg_includes_transport_and_other_charges(self):
        self._receive_ton_purchase(self.item, "2", "100000", transport=Decimal("10000"), other=Decimal("10000"))
        stock = Stock.objects.get(organization=self.org, item=self.item, warehouse=self.warehouse)
        self.assertEqual(stock.quantity, Decimal("2000.00"))
        self.assertEqual(stock.average_cost, Decimal("110.00"))

    def test_6_sell_in_kg_after_ton_purchase_deducts_correctly(self):
        from apps.customers.models import Customer

        self._receive_ton_purchase(self.item, "2", "100000")
        customer = Customer.objects.create(organization=self.org, name="Test Customer", credit_limit=0)
        sale = SalesOrder.objects.create(organization=self.org, customer=customer, warehouse=self.warehouse, created_by=self.user)
        sales_item = SalesItem.objects.create(
            organization=self.org, sale=sale, item=self.item, unit=Item.UNIT_KG,
            quantity_ordered=Decimal("500"), rate=Decimal("150"), line_total=Decimal("75000"),
        )
        sales_services.confirm_sale(sale=sale, user=self.user)
        sales_services.record_delivery(
            sale=sale, warehouse=self.warehouse,
            line_items=[{"sales_item": sales_item, "quantity": Decimal("500")}], user=self.user,
        )
        stock = Stock.objects.get(organization=self.org, item=self.item, warehouse=self.warehouse)
        self.assertEqual(stock.quantity, Decimal("1500.00"))

    def test_7_sell_in_tons_after_ton_purchase_converts_before_deducting(self):
        from apps.customers.models import Customer

        self._receive_ton_purchase(self.item, "2", "100000")
        customer = Customer.objects.create(organization=self.org, name="Test Customer", credit_limit=0)
        sale = SalesOrder.objects.create(organization=self.org, customer=customer, warehouse=self.warehouse, created_by=self.user)
        sales_item = SalesItem.objects.create(
            organization=self.org, sale=sale, item=self.item, unit=Item.UNIT_TON,
            quantity_ordered=Decimal("1"), rate=Decimal("150000"), line_total=Decimal("150000"),
        )
        sales_services.confirm_sale(sale=sale, user=self.user)
        sales_services.record_delivery(
            sale=sale, warehouse=self.warehouse,
            line_items=[{"sales_item": sales_item, "quantity": Decimal("1")}], user=self.user,
        )
        stock = Stock.objects.get(organization=self.org, item=self.item, warehouse=self.warehouse)
        self.assertEqual(stock.quantity, Decimal("1000.00"))

    def test_8_boundary_selling_exact_last_kg_is_allowed(self):
        from apps.customers.models import Customer

        # 0.01 ton = 10 kg (PurchaseItem.quantity only has 2 decimal
        # places, so this is the finest purchase-side quantity
        # representable) — then drain down to exactly 1 kg via an
        # ordinary kg sale before the actual boundary check below, so
        # the boundary itself is tested against a clean "1 kg available"
        # starting point regardless of purchase-side precision.
        self._receive_ton_purchase(self.item, "0.01", "100000")  # 10 kg
        stock = Stock.objects.get(organization=self.org, item=self.item, warehouse=self.warehouse)
        self.assertEqual(stock.quantity, Decimal("10.00"))

        customer = Customer.objects.create(organization=self.org, name="Test Customer", credit_limit=0)

        drain_sale = SalesOrder.objects.create(organization=self.org, customer=customer, warehouse=self.warehouse, created_by=self.user)
        drain_item = SalesItem.objects.create(
            organization=self.org, sale=drain_sale, item=self.item, unit=Item.UNIT_KG,
            quantity_ordered=Decimal("9"), rate=Decimal("150"), line_total=Decimal("1350"),
        )
        sales_services.confirm_sale(sale=drain_sale, user=self.user)
        sales_services.record_delivery(
            sale=drain_sale, warehouse=self.warehouse,
            line_items=[{"sales_item": drain_item, "quantity": Decimal("9")}], user=self.user,
        )
        stock.refresh_from_db()
        self.assertEqual(stock.quantity, Decimal("1.00"))

        sale = SalesOrder.objects.create(organization=self.org, customer=customer, warehouse=self.warehouse, created_by=self.user)
        sales_item = SalesItem.objects.create(
            organization=self.org, sale=sale, item=self.item, unit=Item.UNIT_KG,
            quantity_ordered=Decimal("1"), rate=Decimal("150"), line_total=Decimal("150"),
        )
        sales_services.confirm_sale(sale=sale, user=self.user)  # must NOT be rejected
        sales_services.record_delivery(
            sale=sale, warehouse=self.warehouse,
            line_items=[{"sales_item": sales_item, "quantity": Decimal("1")}], user=self.user,
        )
        stock.refresh_from_db()
        self.assertEqual(stock.quantity, Decimal("0.00"))

    def test_purchase_return_of_tons_converts_before_deducting(self):
        _purchase, purchase_item = self._receive_ton_purchase(self.item, "1", "100000")
        stock = Stock.objects.get(organization=self.org, item=self.item, warehouse=self.warehouse)
        self.assertEqual(stock.quantity, Decimal("1000.00"))

        purchase_return = services.create_purchase_return(
            purchase=_purchase, lines=[{"purchase_item": purchase_item, "returned_quantity": Decimal("0.5")}],
            reason="Quality issue", user=self.user,
        )
        services.approve_purchase_return(purchase_return=purchase_return, user=self.user)
        services.process_purchase_return(purchase_return=purchase_return, user=self.user)

        stock.refresh_from_db()
        self.assertEqual(stock.quantity, Decimal("500.00"))

    def test_mismatched_unit_with_no_conversion_path_is_rejected_not_silently_wrong(self):
        """A unit that isn't kg/ton and doesn't match the item's own
        unit has no known conversion factor — this must be a clear
        validation error, never a silent 1:1 misread (the same failure
        mode as the original bug, just for a different unit pair)."""
        from apps.purchases.models import PurchaseItem

        pieces_item = Item.objects.create(organization=self.org, name="Fittings", unit=Item.UNIT_PCS, selling_price=Decimal("10"))
        purchase = PurchaseOrder.objects.create(
            organization=self.org, supplier=self.supplier, warehouse=self.warehouse, created_by=self.user
        )
        purchase_item = PurchaseItem.objects.create(
            organization=self.org, purchase=purchase, item=pieces_item, unit=Item.UNIT_TON,
            quantity=Decimal("1"), rate=Decimal("100"),
        )
        services.recalculate_purchase_totals(purchase)
        services.change_purchase_status(purchase=purchase, new_status=PurchaseOrder.ORDERED, user=self.user)
        with self.assertRaises(ValidationError):
            services.create_goods_receipt(
                purchase=purchase, lines=[{"purchase_item": purchase_item, "received_quantity": Decimal("1")}],
                user=self.user,
            )


class PurchaseOrganizationIsolationTests(TestCase):
    """A user from Organization A must never see or act on Organization
    B's purchases, suppliers, or inventory items — the API layer's
    org-scoping, not just the service layer."""

    def setUp(self):
        self.org_a = _make_org("Org A")
        self.org_b = _make_org("Org B")
        self.warehouse_a = _make_warehouse(self.org_a)
        self.supplier_a = _make_supplier(self.org_a)
        self.item_a = _make_item(self.org_a)
        self.user_a = _make_user(self.org_a, phone="03001111111")
        self.user_b = _make_user(self.org_b, phone="03002222222")

        self.purchase_a = PurchaseOrder.objects.create(
            organization=self.org_a, supplier=self.supplier_a, warehouse=self.warehouse_a, created_by=self.user_a
        )

        self.client = APIClient()

    def test_user_b_cannot_retrieve_org_a_purchase(self):
        self.client.force_authenticate(user=self.user_b)
        response = self.client.get(f"/api/v1/purchases/purchases/{self.purchase_a.id}/")
        self.assertIn(response.status_code, (403, 404))

    def test_user_b_cannot_list_org_a_purchases(self):
        self.client.force_authenticate(user=self.user_b)
        response = self.client.get("/api/v1/purchases/purchases/")
        self.assertEqual(response.status_code, 200)
        returned_ids = [row["id"] for row in response.data.get("results", response.data)]
        self.assertNotIn(str(self.purchase_a.id), returned_ids)

    def test_user_b_cannot_create_purchase_against_org_a_supplier(self):
        self.client.force_authenticate(user=self.user_b)
        response = self.client.post(
            "/api/v1/purchases/purchases/",
            {
                "supplier": str(self.supplier_a.id),
                "warehouse": str(self.warehouse_a.id),
                "items": [{"item": str(self.item_a.id), "quantity": "5", "rate": "10"}],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)


class PurchasePermissionTests(TestCase):
    """A user with no purchase.* permissions must be refused, matching
    the module plan's permission-code requirements."""

    def setUp(self):
        self.org = _make_org()
        self.warehouse = _make_warehouse(self.org)
        self.supplier = _make_supplier(self.org)
        self.no_permission_user = _make_user(self.org, phone="03003333333", is_superuser=False)
        self.client = APIClient()

    def test_user_without_purchase_view_permission_is_refused(self):
        self.client.force_authenticate(user=self.no_permission_user)
        response = self.client.get("/api/v1/purchases/purchases/")
        self.assertEqual(response.status_code, 403)

    def test_user_with_only_view_permission_cannot_create(self):
        permission, _created = Permission.objects.get_or_create(
            code="purchase.view", defaults={"description": "View purchase orders"}
        )
        role = Role.objects.create(organization=self.org, name="Viewer Only")
        RolePermission.objects.create(role=role, permission=permission)
        UserRole.objects.create(user=self.no_permission_user, role=role)

        self.client.force_authenticate(user=self.no_permission_user)

        list_response = self.client.get("/api/v1/purchases/purchases/")
        self.assertEqual(list_response.status_code, 200)

        create_response = self.client.post(
            "/api/v1/purchases/purchases/",
            {"supplier": str(self.supplier.id), "warehouse": str(self.warehouse.id), "items": []},
            format="json",
        )
        self.assertEqual(create_response.status_code, 403)


class PurchaseInputValidationTests(TestCase):
    """Negative/zero quantities and prices must be rejected with a
    proper 400, never a 500."""

    def setUp(self):
        self.org = _make_org()
        self.warehouse = _make_warehouse(self.org)
        self.supplier = _make_supplier(self.org)
        self.item = _make_item(self.org)
        self.user = _make_user(self.org)
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_negative_quantity_rejected(self):
        response = self.client.post(
            "/api/v1/purchases/purchases/",
            {
                "supplier": str(self.supplier.id),
                "warehouse": str(self.warehouse.id),
                "items": [{"item": str(self.item.id), "quantity": "-5", "rate": "10"}],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_blocked_supplier_cannot_be_used_on_new_purchase(self):
        blocked_supplier = _make_supplier(self.org, name="Blocked Co", status="blocked")
        response = self.client.post(
            "/api/v1/purchases/purchases/",
            {
                "supplier": str(blocked_supplier.id),
                "warehouse": str(self.warehouse.id),
                "items": [{"item": str(self.item.id), "quantity": "5", "rate": "10"}],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_empty_items_rejected(self):
        response = self.client.post(
            "/api/v1/purchases/purchases/",
            {"supplier": str(self.supplier.id), "warehouse": str(self.warehouse.id), "items": []},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
