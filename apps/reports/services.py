"""
Reports business logic.

READ-ONLY aggregation layer over existing ERP data (module brief Section
18, 19, 21). Nothing here writes a row, duplicates a transaction, or
maintains a separate balance/total — every figure is computed straight
from apps.sales / apps.purchases / apps.inventory / apps.employees /
apps.khata's own models and, where one already exists, their own
service-layer aggregation function (apps.khata.services.get_khata_dashboard_summary
in particular, so a Reports figure never drifts from what Khata already
reports for the same underlying data).
"""
from collections import defaultdict
from decimal import Decimal

from django.db.models import Sum, Count

ZERO = Decimal("0.00")


def _sum(queryset, field):
    return queryset.aggregate(t=Sum(field))["t"] or ZERO


def _is_cash(method):
    return (method or "").lower() == "cash"


def _in_range(queryset, field, date_from, date_to):
    if date_from:
        queryset = queryset.filter(**{f"{field}__gte": date_from})
    if date_to:
        queryset = queryset.filter(**{f"{field}__lte": date_to})
    return queryset


# ---------------------------------------------------------------------------
# 2. Business Overview
# ---------------------------------------------------------------------------

def get_business_overview(organization, date_from, date_to):
    from apps.sales.models import SalesOrder, SalesPayment, SalesReturn
    from apps.purchases.models import PurchaseOrder, PurchasePayment, PurchaseReturn
    from apps.khata.services import get_khata_dashboard_summary
    from apps.employees.models import EmployeeLedgerEntry
    from apps.khata.models import KhataPayment

    sales_qs = _in_range(
        SalesOrder.objects.filter(organization=organization).exclude(status__in=[SalesOrder.DRAFT, SalesOrder.CANCELLED]),
        "sale_date", date_from, date_to,
    )
    total_sales = _sum(sales_qs, "grand_total")

    purchases_qs = _in_range(
        PurchaseOrder.objects.filter(organization=organization).exclude(status__in=[PurchaseOrder.DRAFT, PurchaseOrder.CANCELLED]),
        "order_date", date_from, date_to,
    )
    total_purchases = _sum(purchases_qs, "grand_total")

    sales_returns_qs = _in_range(
        SalesReturn.objects.filter(organization=organization, status=SalesReturn.PROCESSED),
        "return_date", date_from, date_to,
    )
    sales_returns_amount = ZERO
    for r in sales_returns_qs.prefetch_related("items__sales_item"):
        sales_returns_amount += sum(
            (ri.quantity_returned * (ri.sales_item.line_total / ri.sales_item.quantity_ordered)
             for ri in r.items.all() if ri.sales_item.quantity_ordered), ZERO
        )

    purchase_returns_qs = _in_range(
        PurchaseReturn.objects.filter(organization=organization, status=PurchaseReturn.PROCESSED),
        "return_date", date_from, date_to,
    )
    purchase_returns_amount = _sum(purchase_returns_qs, "total_return_amount")

    net_sales = total_sales - sales_returns_amount
    net_purchases = total_purchases - purchase_returns_amount

    khata_summary = get_khata_dashboard_summary(organization)

    sales_payments_qs = _in_range(
        SalesPayment.objects.filter(sale__organization=organization, is_cancelled=False, is_refund=False),
        "payment_date", date_from, date_to,
    )
    purchase_payments_qs = _in_range(
        PurchasePayment.objects.filter(purchase__organization=organization),
        "payment_date", date_from, date_to,
    )
    khata_received_qs = _in_range(
        KhataPayment.objects.filter(organization=organization, is_cancelled=False, direction=KhataPayment.RECEIVED),
        "payment_date", date_from, date_to,
    )
    khata_paid_qs = _in_range(
        KhataPayment.objects.filter(organization=organization, is_cancelled=False, direction=KhataPayment.PAID),
        "payment_date", date_from, date_to,
    )
    employee_cash_out_types = [EmployeeLedgerEntry.SALARY_PAYMENT, EmployeeLedgerEntry.ADVANCE, EmployeeLedgerEntry.OTHER_PAYMENT]
    employee_cash_out_qs = _in_range(
        EmployeeLedgerEntry.objects.filter(organization=organization, is_cancelled=False, entry_type__in=employee_cash_out_types),
        "transaction_date", date_from, date_to,
    )

    total_received = _sum(sales_payments_qs, "amount") + _sum(khata_received_qs, "amount")
    total_paid = _sum(purchase_payments_qs, "amount") + _sum(khata_paid_qs, "amount") + _sum(employee_cash_out_qs, "amount")

    cash_received = (
        _sum(sales_payments_qs.filter(payment_method=SalesPayment.CASH), "amount")
        + _sum(khata_received_qs.filter(payment_method="cash"), "amount")
    )
    bank_received = total_received - cash_received

    cash_paid = (
        _sum(purchase_payments_qs.filter(method="cash"), "amount")
        + _sum(khata_paid_qs.filter(payment_method="cash"), "amount")
        + _sum(employee_cash_out_qs.filter(payment_method="cash"), "amount")
    )
    bank_paid = total_paid - cash_paid

    return {
        "total_sales": total_sales,
        "total_purchases": total_purchases,
        "sales_returns": sales_returns_amount,
        "purchase_returns": purchase_returns_amount,
        "net_sales": net_sales,
        "net_purchases": net_purchases,
        "gross_profit": None,
        "gross_profit_note": (
            "Not shown — the Sales module does not record a per-line cost basis (COGS), "
            "so a reliable gross margin cannot be computed without approximating (module "
            "brief Section 18 prohibits approximated financial values)."
        ),
        "customer_receivables": khata_summary["customer_receivable"],
        "supplier_payables": khata_summary["supplier_payable"],
        "employee_payables": khata_summary["employee_outstanding"],
        "outstanding_loans_receivable": khata_summary["loan_receivable"],
        "outstanding_loans_payable": khata_summary["loan_payable"],
        "total_payments_received": total_received,
        "total_payments_made": total_paid,
        "cash_received": cash_received,
        "cash_paid": cash_paid,
        "bank_received": bank_received,
        "bank_paid": bank_paid,
    }


# ---------------------------------------------------------------------------
# 3. Sales Report
# ---------------------------------------------------------------------------

def get_sales_report(organization, date_from, date_to, *, customer_id=None, item_id=None,
                      status=None, payment_status=None, payment_method=None):
    from apps.sales.models import SalesOrder, SalesItem, SalesPayment, SalesReturn

    orders = SalesOrder.objects.filter(organization=organization).select_related("customer", "warehouse")
    orders = _in_range(orders, "sale_date", date_from, date_to)
    if customer_id:
        orders = orders.filter(customer_id=customer_id)
    if status:
        orders = orders.filter(status=status)
    if payment_status:
        orders = orders.filter(payment_status=payment_status)
    if item_id:
        orders = orders.filter(items__item_id=item_id).distinct()

    non_draft_cancelled = orders.exclude(status__in=[SalesOrder.DRAFT, SalesOrder.CANCELLED])

    total_sales = _sum(non_draft_cancelled, "grand_total")
    number_of_sales = non_draft_cancelled.count()
    paid_sales = non_draft_cancelled.filter(payment_status=SalesOrder.PAID).count()
    partially_paid_sales = non_draft_cancelled.filter(payment_status=SalesOrder.PARTIALLY_PAID).count()
    unpaid_sales = non_draft_cancelled.filter(payment_status=SalesOrder.UNPAID).count()
    overdue_sales = non_draft_cancelled.filter(payment_status=SalesOrder.OVERDUE).count()

    returns_qs = _in_range(
        SalesReturn.objects.filter(organization=organization, status=SalesReturn.PROCESSED, sale__in=non_draft_cancelled),
        "return_date", date_from, date_to,
    )
    returned_amount = ZERO
    return_count = returns_qs.count()
    for r in returns_qs.prefetch_related("items__sales_item"):
        returned_amount += sum(
            (ri.quantity_returned * (ri.sales_item.line_total / ri.sales_item.quantity_ordered)
             for ri in r.items.all() if ri.sales_item.quantity_ordered), ZERO
        )
    net_sales = total_sales - returned_amount

    by_customer = defaultdict(lambda: {"customer": "", "total": ZERO, "count": 0})
    for o in non_draft_cancelled:
        key = o.customer_id or f"walkin:{o.walk_in_customer_name}"
        by_customer[key]["customer"] = o.customer_display_name
        by_customer[key]["total"] += o.grand_total
        by_customer[key]["count"] += 1
    top_customers = sorted(by_customer.values(), key=lambda r: r["total"], reverse=True)[:10]

    item_lines = SalesItem.objects.filter(sale__in=non_draft_cancelled).select_related("item")
    by_item = defaultdict(lambda: {"item": "", "quantity": Decimal("0"), "total": ZERO})
    for line in item_lines:
        key = line.item_id
        by_item[key]["item"] = line.item.name
        by_item[key]["quantity"] += line.quantity_ordered
        by_item[key]["total"] += line.line_total
    top_items = sorted(by_item.values(), key=lambda r: r["total"], reverse=True)[:10]

    payments_qs = SalesPayment.objects.filter(sale__in=non_draft_cancelled, is_cancelled=False, is_refund=False)
    if payment_method:
        payments_qs = payments_qs.filter(payment_method=payment_method)
    method_breakdown = list(
        payments_qs.values("payment_method").annotate(total=Sum("amount"), count=Count("id")).order_by("-total")
    )

    register = []
    register_qs = non_draft_cancelled if not payment_method else non_draft_cancelled.filter(payments__payment_method=payment_method).distinct()
    for o in register_qs.order_by("-sale_date")[:500]:
        register.append({
            "sale_number": o.sale_number,
            "date": o.sale_date,
            "customer": o.customer_display_name,
            "items": o.items.count(),
            "total": o.grand_total,
            "paid": o.amount_paid,
            "outstanding": o.amount_due,
            "status": o.get_status_display(),
            "payment_status": o.get_payment_status_display(),
        })

    return {
        "summary": {
            "total_sales": total_sales,
            "number_of_sales": number_of_sales,
            "paid_sales": paid_sales,
            "partially_paid_sales": partially_paid_sales,
            "unpaid_sales": unpaid_sales,
            "overdue_sales": overdue_sales,
            "sales_returns": return_count,
            "returned_amount": returned_amount,
            "net_sales": net_sales,
        },
        "top_customers": top_customers,
        "top_items": top_items,
        "payment_method_breakdown": method_breakdown,
        "register": register,
        "register_truncated": register_qs.count() > 500,
    }


# ---------------------------------------------------------------------------
# 4. Purchase Report
# ---------------------------------------------------------------------------

def get_purchase_report(organization, date_from, date_to, *, supplier_id=None, item_id=None,
                         status=None, payment_status=None, payment_method=None):
    from apps.purchases.models import PurchaseOrder, PurchaseItem, PurchasePayment, PurchaseReturn

    orders = PurchaseOrder.objects.filter(organization=organization).select_related("supplier", "warehouse")
    orders = _in_range(orders, "order_date", date_from, date_to)
    if supplier_id:
        orders = orders.filter(supplier_id=supplier_id)
    if status:
        orders = orders.filter(status=status)
    if payment_status:
        orders = orders.filter(payment_status=payment_status)
    if item_id:
        orders = orders.filter(items__item_id=item_id).distinct()

    non_draft_cancelled = orders.exclude(status__in=[PurchaseOrder.DRAFT, PurchaseOrder.CANCELLED])

    total_purchases = _sum(non_draft_cancelled, "grand_total")
    number_of_purchases = non_draft_cancelled.count()
    paid_purchases = non_draft_cancelled.filter(payment_status=PurchaseOrder.PAID).count()
    partially_paid_purchases = non_draft_cancelled.filter(payment_status=PurchaseOrder.PARTIALLY_PAID).count()
    unpaid_purchases = non_draft_cancelled.filter(payment_status=PurchaseOrder.UNPAID).count()
    outstanding_payable = _sum(non_draft_cancelled, "grand_total") - _sum(non_draft_cancelled, "amount_paid")

    returns_qs = _in_range(
        PurchaseReturn.objects.filter(organization=organization, status=PurchaseReturn.PROCESSED, purchase__in=non_draft_cancelled),
        "return_date", date_from, date_to,
    )
    returned_amount = _sum(returns_qs, "total_return_amount")
    net_purchases = total_purchases - returned_amount

    by_supplier = defaultdict(lambda: {"supplier": "", "total": ZERO, "count": 0})
    for o in non_draft_cancelled.select_related("supplier"):
        by_supplier[o.supplier_id]["supplier"] = o.supplier.company_name
        by_supplier[o.supplier_id]["total"] += o.grand_total
        by_supplier[o.supplier_id]["count"] += 1
    top_suppliers = sorted(by_supplier.values(), key=lambda r: r["total"], reverse=True)[:10]

    item_lines = PurchaseItem.objects.filter(purchase__in=non_draft_cancelled).select_related("item")
    by_item = defaultdict(lambda: {"item": "", "quantity": Decimal("0"), "total": ZERO})
    for line in item_lines:
        key = line.item_id
        by_item[key]["item"] = line.item.name
        by_item[key]["quantity"] += line.quantity
        by_item[key]["total"] += line.line_total
    top_items = sorted(by_item.values(), key=lambda r: r["total"], reverse=True)[:10]

    payments_qs = PurchasePayment.objects.filter(purchase__in=non_draft_cancelled)
    if payment_method:
        payments_qs = payments_qs.filter(method=payment_method)
    method_breakdown = list(
        payments_qs.values("method").annotate(total=Sum("amount"), count=Count("id")).order_by("-total")
    )

    register = []
    register_qs = non_draft_cancelled if not payment_method else non_draft_cancelled.filter(payments__method=payment_method).distinct()
    for o in register_qs.order_by("-order_date")[:500]:
        register.append({
            "purchase_number": o.purchase_number,
            "date": o.order_date,
            "supplier": o.supplier.company_name,
            "items": o.items.count(),
            "total": o.grand_total,
            "paid": o.amount_paid,
            "outstanding": o.grand_total - o.amount_paid,
            "status": o.get_status_display(),
            "payment_status": o.get_payment_status_display(),
        })

    return {
        "summary": {
            "total_purchases": total_purchases,
            "number_of_purchases": number_of_purchases,
            "paid_purchases": paid_purchases,
            "partially_paid_purchases": partially_paid_purchases,
            "unpaid_purchases": unpaid_purchases,
            "outstanding_supplier_payable": outstanding_payable,
            "purchase_returns": returns_qs.count(),
            "returned_amount": returned_amount,
            "net_purchases": net_purchases,
        },
        "top_suppliers": top_suppliers,
        "top_items": top_items,
        "payment_method_breakdown": method_breakdown,
        "register": register,
        "register_truncated": register_qs.count() > 500,
    }


# ---------------------------------------------------------------------------
# 5. Inventory Report
# ---------------------------------------------------------------------------

def get_inventory_report(organization, *, warehouse_id=None, category_id=None, low_stock_only=False):
    from apps.inventory.models import Item, Stock

    items = Item.objects.filter(organization=organization, is_deleted=False)
    if category_id:
        items = items.filter(category_id=category_id)

    stock_qs = Stock.objects.filter(organization=organization, item__is_deleted=False).select_related("item", "warehouse")
    if warehouse_id:
        stock_qs = stock_qs.filter(warehouse_id=warehouse_id)

    stock_by_item = defaultdict(lambda: {"quantity": Decimal("0"), "value": ZERO})
    warehouse_breakdown = defaultdict(lambda: {"warehouse": "", "quantity": Decimal("0"), "value": ZERO})
    for s in stock_qs:
        stock_by_item[s.item_id]["quantity"] += s.quantity
        stock_by_item[s.item_id]["value"] += s.quantity * s.average_cost
        warehouse_breakdown[s.warehouse_id]["warehouse"] = s.warehouse.name
        warehouse_breakdown[s.warehouse_id]["quantity"] += s.quantity
        warehouse_breakdown[s.warehouse_id]["value"] += s.quantity * s.average_cost

    current_stock_qty = sum((v["quantity"] for v in stock_by_item.values()), Decimal("0"))
    total_stock_value = sum((v["value"] for v in stock_by_item.values()), ZERO)

    low_stock, out_of_stock, valuation_rows = [], [], []
    for item in items.select_related("category"):
        qty = stock_by_item.get(item.id, {}).get("quantity", Decimal("0"))
        value = stock_by_item.get(item.id, {}).get("value", ZERO)
        row = {
            "item_code": item.item_code,
            "item": item.name,
            "unit": item.get_unit_display(),
            "quantity": qty,
            "purchase_price": item.purchase_price,
            "selling_price": item.selling_price,
            "value": value,
        }
        if item.selling_price and item.purchase_price:
            row["margin_per_unit"] = item.selling_price - item.purchase_price
        valuation_rows.append(row)
        if qty <= 0:
            out_of_stock.append(row)
        elif item.minimum_stock_level and qty <= item.minimum_stock_level:
            low_stock.append(row)

    if low_stock_only:
        valuation_rows = low_stock + out_of_stock

    return {
        "summary": {
            "current_stock_quantity": current_stock_qty,
            "stock_value": total_stock_value,
            "total_items": items.count(),
            "low_stock_count": len(low_stock),
            "out_of_stock_count": len(out_of_stock),
        },
        "low_stock_items": low_stock,
        "out_of_stock_items": out_of_stock,
        "warehouse_breakdown": list(warehouse_breakdown.values()),
        "valuation": valuation_rows,
    }


def get_stock_movement_report(organization, date_from, date_to, *, item_id=None, warehouse_id=None):
    """
    Per-item opening/purchased/sold/returned/adjusted/closing quantities
    (module brief Section 5's worked example), built entirely from
    apps.inventory.StockMovement — the immutable movement ledger that is
    already the single source of truth for every quantity change.
    """
    from apps.inventory.models import Item, StockMovement

    items = Item.objects.filter(organization=organization, is_deleted=False)
    if item_id:
        items = items.filter(id=item_id)

    rows = []
    for item in items:
        movements = StockMovement.objects.filter(organization=organization, item=item)
        if warehouse_id:
            movements = movements.filter(warehouse_id=warehouse_id)

        opening_qty = Decimal("0")
        if date_from:
            before = movements.filter(created_at__date__lt=date_from).order_by("created_at").last()
            opening_qty = before.after_quantity if before else Decimal("0")
            if not before:
                first_in_range = movements.filter(created_at__date__gte=date_from).order_by("created_at").first()
                opening_qty = first_in_range.before_quantity if first_in_range else Decimal("0")

        period_movements = movements
        if date_from:
            period_movements = period_movements.filter(created_at__date__gte=date_from)
        if date_to:
            period_movements = period_movements.filter(created_at__date__lte=date_to)

        purchased = _sum(period_movements.filter(movement_type=StockMovement.RECEIPT), "quantity")
        sold = abs(_sum(period_movements.filter(movement_type=StockMovement.ISSUE), "quantity"))
        returned = _sum(period_movements.filter(movement_type=StockMovement.RETURN), "quantity")
        adjusted = _sum(period_movements.filter(movement_type=StockMovement.ADJUSTMENT), "quantity")
        transfer_net = _sum(period_movements.filter(movement_type=StockMovement.TRANSFER_IN), "quantity") \
            + _sum(period_movements.filter(movement_type=StockMovement.TRANSFER_OUT), "quantity")

        last_movement = period_movements.order_by("created_at").last()
        closing_qty = last_movement.after_quantity if last_movement else opening_qty

        rows.append({
            "item_code": item.item_code,
            "item": item.name,
            "unit": item.get_unit_display(),
            "opening_quantity": opening_qty,
            "purchased_quantity": purchased,
            "sold_quantity": sold,
            "returned_quantity": returned,
            "adjusted_quantity": adjusted,
            "transferred_quantity": transfer_net,
            "closing_quantity": closing_qty,
        })

    return {"rows": rows}


# ---------------------------------------------------------------------------
# 6. Employee Report
# ---------------------------------------------------------------------------

def get_employee_report(organization, date_from, date_to, *, employee_id=None, department_id=None):
    from apps.employees.models import Employee, Attendance, EmployeeLedgerEntry, EmployeeAdvance

    employees = Employee.objects.filter(organization=organization, is_deleted=False).select_related("department", "designation")
    if employee_id:
        employees = employees.filter(id=employee_id)
    if department_id:
        employees = employees.filter(department_id=department_id)

    attendance_qs = _in_range(Attendance.objects.filter(organization=organization, employee__in=employees), "date", date_from, date_to)
    attendance_summary = {
        row["status"]: row["count"]
        for row in attendance_qs.values("status").annotate(count=Count("id"))
    }

    ledger_qs = _in_range(
        EmployeeLedgerEntry.objects.filter(organization=organization, employee__in=employees, is_cancelled=False),
        "transaction_date", date_from, date_to,
    )
    total_earned = _sum(ledger_qs.filter(direction=EmployeeLedgerEntry.CREDIT), "amount")
    total_paid = _sum(ledger_qs.filter(entry_type=EmployeeLedgerEntry.SALARY_PAYMENT), "amount")
    total_advances_given = _sum(ledger_qs.filter(entry_type=EmployeeLedgerEntry.ADVANCE), "amount")
    total_bonuses = _sum(ledger_qs.filter(entry_type=EmployeeLedgerEntry.BONUS), "amount")
    total_overtime = _sum(ledger_qs.filter(entry_type=EmployeeLedgerEntry.OVERTIME), "amount")
    total_fines = _sum(ledger_qs.filter(entry_type=EmployeeLedgerEntry.FINE), "amount")
    total_deductions = _sum(ledger_qs.filter(entry_type=EmployeeLedgerEntry.DEDUCTION), "amount")

    outstanding_advance_total = _sum(
        EmployeeAdvance.objects.filter(organization=organization, employee__in=employees, status=EmployeeAdvance.OUTSTANDING),
        "remaining_amount",
    )

    statements = []
    for emp in employees:
        emp_entries = ledger_qs.filter(employee=emp)
        earned = _sum(emp_entries.filter(direction=EmployeeLedgerEntry.CREDIT), "amount")
        paid = _sum(emp_entries.filter(entry_type=EmployeeLedgerEntry.SALARY_PAYMENT), "amount")
        advances = _sum(emp_entries.filter(entry_type=EmployeeLedgerEntry.ADVANCE), "amount")
        deductions = _sum(emp_entries.filter(entry_type__in=[EmployeeLedgerEntry.FINE, EmployeeLedgerEntry.DEDUCTION]), "amount")
        statements.append({
            "employee_code": emp.employee_code,
            "employee": emp.full_name,
            "department": emp.department.name if emp.department_id else "",
            "total_earned": earned,
            "total_paid": paid,
            "total_advances": advances,
            "outstanding_advance": emp.outstanding_advance_total,
            "total_deductions": deductions,
            "current_payable": emp.current_balance,
        })

    return {
        "summary": {
            "employee_count": employees.count(),
            "total_earned": total_earned,
            "total_paid": total_paid,
            "total_advances_given": total_advances_given,
            "outstanding_advance_total": outstanding_advance_total,
            "total_bonuses": total_bonuses,
            "total_overtime": total_overtime,
            "total_fines": total_fines,
            "total_deductions": total_deductions,
            "attendance_summary": attendance_summary,
        },
        "employee_statements": statements,
    }


# ---------------------------------------------------------------------------
# 7. Khata Report
# ---------------------------------------------------------------------------

def get_khata_report(organization, date_from, date_to, *, transaction_type=None):
    from apps.customers.models import Customer
    from apps.customers.serializers import _current_balance
    from apps.suppliers.models import Supplier
    from apps.employees.models import Employee
    from apps.khata.models import Loan, KhataAdjustment, KhataPayment
    from apps.khata.services import get_khata_dashboard_summary, get_aging_buckets

    khata_summary = get_khata_dashboard_summary(organization)

    customer_rows = []
    for c in Customer.objects.filter(organization=organization, is_deleted=False):
        balance = _current_balance(c)
        if balance != 0:
            customer_rows.append({
                "customer": c.name, "customer_code": c.customer_code, "outstanding_balance": balance,
            })
    customer_rows.sort(key=lambda r: r["outstanding_balance"], reverse=True)

    supplier_rows = []
    for s in Supplier.objects.filter(organization=organization, is_deleted=False):
        if s.current_balance != 0:
            supplier_rows.append({
                "supplier": s.company_name, "supplier_code": s.supplier_code, "outstanding_payable": s.current_balance,
            })
    supplier_rows.sort(key=lambda r: r["outstanding_payable"], reverse=True)

    employee_rows = []
    for e in Employee.objects.filter(organization=organization, is_deleted=False, current_balance__gt=0):
        employee_rows.append({
            "employee": e.full_name, "employee_code": e.employee_code, "outstanding_balance": e.current_balance,
        })
    employee_rows.sort(key=lambda r: r["outstanding_balance"], reverse=True)

    loans_qs = Loan.objects.filter(organization=organization).exclude(status=Loan.CANCELLED)
    loan_rows = [{
        "loan_number": l.loan_number, "counterparty": l.counterparty_name, "direction": l.get_direction_display(),
        "principal": l.principal_amount, "paid": l.total_repaid, "remaining": l.outstanding_amount,
        "status": l.get_status_display(), "due_date": l.due_date,
    } for l in loans_qs]

    aging_receivable = get_aging_buckets(
        (c.created_at.date(), _current_balance(c)) for c in Customer.objects.filter(organization=organization, is_deleted=False)
        if _current_balance(c) > 0
    )
    aging_payable = get_aging_buckets(
        (s.created_at.date(), s.current_balance) for s in Supplier.objects.filter(organization=organization, is_deleted=False)
        if s.current_balance > 0
    )

    adjustments_qs = _in_range(
        KhataAdjustment.objects.filter(organization=organization), "adjustment_date", date_from, date_to
    )
    if transaction_type:
        adjustments_qs = adjustments_qs.filter(party_type=transaction_type)
    adjustment_rows = [{
        "date": a.adjustment_date, "type": a.get_adjustment_type_display(), "party": a.party_display_name,
        "amount": a.amount, "reason": a.reason, "reference": a.adjustment_number,
    } for a in adjustments_qs.order_by("-adjustment_date")[:300]]

    payments_qs = _in_range(
        KhataPayment.objects.filter(organization=organization, is_cancelled=False), "payment_date", date_from, date_to
    )
    payment_rows = [{
        "date": p.payment_date, "type": p.get_direction_display(), "account": p.account_name,
        "amount": p.amount, "method": p.get_payment_method_display(), "reference": p.payment_number,
    } for p in payments_qs.order_by("-payment_date")[:300]]

    return {
        "summary": khata_summary,
        "customer_receivables": customer_rows,
        "supplier_payables": supplier_rows,
        "employee_payables": employee_rows,
        "loans": loan_rows,
        "aging_receivable": aging_receivable,
        "aging_payable": aging_payable,
        "adjustments": adjustment_rows,
        "khata_payments": payment_rows,
    }


# ---------------------------------------------------------------------------
# 8. Payment Report
# ---------------------------------------------------------------------------

def get_payment_report(organization, date_from, date_to, *, method=None, entity_type=None):
    from apps.sales.models import SalesPayment
    from apps.purchases.models import PurchasePayment
    from apps.khata.models import KhataPayment, LoanRepayment
    from apps.employees.models import EmployeeLedgerEntry

    rows = []

    sp_qs = _in_range(
        SalesPayment.objects.filter(sale__organization=organization, is_cancelled=False).select_related("sale__customer"),
        "payment_date", date_from, date_to,
    )
    if method:
        sp_qs = sp_qs.filter(payment_method=method)
    for p in sp_qs:
        rows.append({
            "date": p.payment_date, "reference": p.sale.sale_number, "entity": p.sale.customer_display_name,
            "type": "Refund to Customer" if p.is_refund else "Customer Payment", "amount": p.amount,
            "method": p.get_payment_method_display(), "notes": p.notes,
        })

    pp_qs = _in_range(
        PurchasePayment.objects.filter(purchase__organization=organization).select_related("purchase__supplier"),
        "payment_date", date_from, date_to,
    )
    if method:
        pp_qs = pp_qs.filter(method=method)
    for p in pp_qs:
        rows.append({
            "date": p.payment_date, "reference": p.purchase.purchase_number, "entity": p.purchase.supplier.company_name,
            "type": "Supplier Payment", "amount": p.amount, "method": p.get_method_display(), "notes": p.notes,
        })

    kp_qs = _in_range(KhataPayment.objects.filter(organization=organization, is_cancelled=False), "payment_date", date_from, date_to)
    if method:
        kp_qs = kp_qs.filter(payment_method=method)
    for p in kp_qs:
        rows.append({
            "date": p.payment_date, "reference": p.payment_number, "entity": p.account_name,
            "type": p.get_direction_display(), "amount": p.amount, "method": p.get_payment_method_display(), "notes": p.notes,
        })

    lr_qs = _in_range(
        LoanRepayment.objects.filter(organization=organization, is_cancelled=False).select_related("loan"),
        "payment_date", date_from, date_to,
    )
    if method:
        lr_qs = lr_qs.filter(payment_method=method)
    for r in lr_qs:
        rows.append({
            "date": r.payment_date, "reference": r.loan.loan_number, "entity": r.loan.counterparty_name,
            "type": "Loan Repayment", "amount": r.amount, "method": r.get_payment_method_display(), "notes": r.notes,
        })

    emp_qs = _in_range(
        EmployeeLedgerEntry.objects.filter(
            organization=organization, is_cancelled=False,
            entry_type__in=[EmployeeLedgerEntry.SALARY_PAYMENT, EmployeeLedgerEntry.ADVANCE, EmployeeLedgerEntry.OTHER_PAYMENT],
        ).select_related("employee"),
        "transaction_date", date_from, date_to,
    )
    if method:
        emp_qs = emp_qs.filter(payment_method=method)
    for e in emp_qs:
        rows.append({
            "date": e.transaction_date, "reference": e.reference, "entity": e.employee.full_name,
            "type": e.get_entry_type_display(), "amount": e.amount, "method": e.get_payment_method_display() or "—", "notes": e.notes,
        })

    if entity_type == "customer":
        rows = [r for r in rows if r["type"] in ("Customer Payment", "Refund to Customer")]
    elif entity_type == "supplier":
        rows = [r for r in rows if r["type"] == "Supplier Payment"]
    elif entity_type == "employee":
        rows = [r for r in rows if r["type"] in ("Salary / Wage Payment", "Advance", "Other Payment")]
    elif entity_type == "loan":
        rows = [r for r in rows if r["type"] == "Loan Repayment"]

    rows.sort(key=lambda r: r["date"], reverse=True)

    total_received = sum((r["amount"] for r in rows if r["type"] in ("Customer Payment", "Money Received")), ZERO)
    total_made = sum((r["amount"] for r in rows if r["type"] not in ("Customer Payment", "Money Received")), ZERO)
    cash_total = sum((r["amount"] for r in rows if (r["method"] or "").lower() == "cash"), ZERO)
    bank_total = sum((r["amount"] for r in rows if (r["method"] or "").lower() != "cash"), ZERO)

    by_method = defaultdict(lambda: ZERO)
    for r in rows:
        by_method[r["method"]] += r["amount"]

    return {
        "summary": {
            "total_received": total_received,
            "total_made": total_made,
            "cash_total": cash_total,
            "bank_total": bank_total,
        },
        "method_breakdown": [{"method": k, "total": v} for k, v in by_method.items()],
        "rows": rows[:500],
        "rows_truncated": len(rows) > 500,
    }


# ---------------------------------------------------------------------------
# 9. Returns & Adjustments Report
# ---------------------------------------------------------------------------

def get_returns_adjustments_report(organization, date_from, date_to):
    from apps.sales.models import SalesReturn
    from apps.purchases.models import PurchaseReturn
    from apps.khata.models import KhataAdjustment

    sales_returns_qs = _in_range(
        SalesReturn.objects.filter(organization=organization).select_related("sale__customer"),
        "return_date", date_from, date_to,
    ).prefetch_related("items__sales_item")
    sales_returns = []
    for r in sales_returns_qs:
        amount = sum(
            (ri.quantity_returned * (ri.sales_item.line_total / ri.sales_item.quantity_ordered)
             for ri in r.items.all() if ri.sales_item.quantity_ordered), ZERO
        )
        sales_returns.append({
            "return_number": r.return_number, "date": r.return_date, "customer": r.sale.customer_display_name,
            "items": r.items.count(), "quantity": sum((ri.quantity_returned for ri in r.items.all()), Decimal("0")),
            "amount": amount, "reason": r.reason, "status": r.get_status_display(),
        })

    purchase_returns_qs = _in_range(
        PurchaseReturn.objects.filter(organization=organization).select_related("supplier"),
        "return_date", date_from, date_to,
    ).prefetch_related("items")
    purchase_returns = [{
        "return_number": r.return_number, "date": r.return_date, "supplier": r.supplier.company_name,
        "items": r.items.count(), "quantity": sum((ri.returned_quantity for ri in r.items.all()), Decimal("0")),
        "amount": r.total_return_amount, "reason": r.reason, "status": r.get_status_display(),
    } for r in purchase_returns_qs]

    adjustments_qs = _in_range(
        KhataAdjustment.objects.filter(organization=organization).select_related("created_by"),
        "adjustment_date", date_from, date_to,
    )
    adjustments = [{
        "date": a.adjustment_date, "type": a.get_adjustment_type_display(), "entity": a.party_display_name,
        "amount": a.amount, "reason": a.reason, "created_by": a.created_by.get_full_name() if a.created_by_id else "",
        "status": "Reversed" if a.is_reversed else "Active",
    } for a in adjustments_qs.order_by("-adjustment_date")]

    return {
        "sales_returns": sales_returns,
        "purchase_returns": purchase_returns,
        "adjustments": adjustments,
        "summary": {
            "sales_returns_total": sum((r["amount"] for r in sales_returns), ZERO),
            "purchase_returns_total": sum((r["amount"] for r in purchase_returns), ZERO),
            "adjustments_total": sum((a["amount"] for a in adjustments), ZERO),
        },
    }


# ---------------------------------------------------------------------------
# Employee Statement — daily vs. monthly-aggregated detail level
# ---------------------------------------------------------------------------

# Threshold in days for "up to one month" (Reports Polish brief, Section 5:
# "up to 30 days" -> daily; longer -> monthly). 31 rather than a strict 30
# so a full single-calendar-month statement (28-31 days, e.g. "This Month"
# or "Previous Month") still gets daily detail — the brief's own worked
# examples treat "one month" and "30 days" as the same case.
DAILY_DETAIL_MAX_DAYS = 31

MONTHLY_BUCKET_FIELDS = [
    ("total_earnings", "Total Earnings"),
    ("salary_payments", "Salary/Wage Payments"),
    ("advances", "Advances"),
    ("bonuses", "Bonuses"),
    ("overtime", "Overtime"),
    ("fines", "Fines"),
    ("deductions", "Deductions"),
    ("adjustments", "Adjustments"),
]


def get_employee_statement_for_reports(employee, date_from, date_to):
    """
    Reports-only wrapper around the Employee Khata ledger. Does NOT modify
    or replace apps.khata.services.get_employee_statement — that function
    is shared with the Khata module's own EmployeeKhataPage and must keep
    behaving exactly as it does today. Instead, for a long date range this
    reads the same underlying apps.employees.EmployeeLedgerEntry rows
    directly and groups them month-by-month, entirely within apps.reports,
    so nothing outside this module is affected (Reports Polish brief,
    Sections 4-6).

    Returns {"detail_level": "daily", ...same shape as
    khata.services.get_employee_statement...} for a short range, or
    {"detail_level": "monthly", "monthly_rows": [...], "closing_balance",
    "closing_balance_label", ...} for a long one. Either way,
    `closing_balance` is always the same real balance_after value taken
    straight from the ledger — grouping never re-derives or approximates it
    (Section 6: "employee balances remain exactly correct after
    aggregation").
    """
    from apps.employees.models import EmployeeLedgerEntry
    from apps.khata.services import get_employee_statement

    period_days = (date_to - date_from).days + 1 if (date_from and date_to) else None
    if period_days is None or period_days <= DAILY_DETAIL_MAX_DAYS:
        statement = get_employee_statement(employee, date_from, date_to)
        statement["detail_level"] = "daily"
        return statement

    entries = EmployeeLedgerEntry.objects.filter(employee=employee, is_cancelled=False)
    if date_from:
        entries = entries.filter(transaction_date__gte=date_from)
    if date_to:
        entries = entries.filter(transaction_date__lte=date_to)

    CATEGORY_BY_TYPE = {
        EmployeeLedgerEntry.EARNING: "total_earnings",
        EmployeeLedgerEntry.OTHER_EARNING: "total_earnings",
        EmployeeLedgerEntry.SALARY_PAYMENT: "salary_payments",
        EmployeeLedgerEntry.ADVANCE: "advances",
        EmployeeLedgerEntry.BONUS: "bonuses",
        EmployeeLedgerEntry.OVERTIME: "overtime",
        EmployeeLedgerEntry.FINE: "fines",
        EmployeeLedgerEntry.DEDUCTION: "deductions",
        EmployeeLedgerEntry.ADJUSTMENT: "adjustments",
    }

    buckets = {}
    order = []
    for e in entries.order_by("transaction_date", "created_at"):
        key = (e.transaction_date.year, e.transaction_date.month)
        if key not in buckets:
            buckets[key] = {
                "month": e.transaction_date.strftime("%B %Y"),
                "total_earnings": ZERO, "salary_payments": ZERO, "advances": ZERO,
                "bonuses": ZERO, "overtime": ZERO, "fines": ZERO, "deductions": ZERO,
                "adjustments": ZERO, "closing_balance": ZERO,
            }
            order.append(key)
        category = CATEGORY_BY_TYPE.get(e.entry_type)
        if category == "adjustments":
            # ADJUSTMENT is the one entry_type that can be either CREDIT or
            # DEBIT (apps.employees.models.EmployeeLedgerEntry -
            # "ADJUSTMENT intentionally excluded from both [CREDIT_TYPES/
            # DEBIT_TYPES] sets — its direction is chosen per-entry"), so a
            # flat sum of magnitudes would hide whether a month's
            # adjustments net increased or decreased what's owed. Every
            # other category always has one fixed direction, so a plain
            # magnitude sum there already matches what "Total X" means.
            signed = e.amount if e.direction == EmployeeLedgerEntry.CREDIT else -e.amount
            buckets[key]["adjustments"] += signed
        elif category:
            buckets[key][category] += e.amount
        buckets[key]["closing_balance"] = e.balance_after  # last entry in the month wins (chronological order)

    monthly_rows = [buckets[key] for key in order]
    closing_balance = monthly_rows[-1]["closing_balance"] if monthly_rows else employee.current_balance

    return {
        "employee_id": employee.id,
        "employee_name": employee.full_name,
        "detail_level": "monthly",
        "monthly_rows": monthly_rows,
        "closing_balance": closing_balance,
        "closing_balance_label": "Owed to Employee" if closing_balance > 0 else ("Overpaid / Employee Owes" if closing_balance < 0 else "Settled"),
    }
