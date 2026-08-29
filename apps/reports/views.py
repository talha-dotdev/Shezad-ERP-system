"""
Reports API views.

Every view:
  - requires authentication + a Reports permission code (module brief
    Section 17 — reused apps.core.permissions.HasPermissionCode /
    apps.accounts Role-Permission system, nothing new invented).
  - is org-scoped implicitly (every services.py function takes
    `request.user.organization` and every query inside it filters by
    that organization — never trusts a client-supplied org id).
  - supports `?export=pdf` / `?export=xlsx` / `?export=csv` to download
    a real generated document instead of the default JSON body (module
    brief Section 10).
  - supports `?date_range=this_month|this_week|...|custom` plus
    `date_from`/`date_to` for custom (Section 14).
"""
from datetime import date
import os

from django.http import HttpResponse
from rest_framework import views, permissions
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError, NotFound

from apps.core.branding import resolve_logo_path, resolve_logo_url
from apps.core.permissions import HasPermissionCode
from apps.core.settings_registry import get_setting_value

from . import services, exporters
from .dateranges import resolve_date_range, range_label


def _parse_date(value, field):
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValidationError({field: "Use YYYY-MM-DD."})


class ReportBaseView(views.APIView):
    permission_classes = [permissions.IsAuthenticated, HasPermissionCode]
    required_permission_code = "reports.view"
    report_title = "Report"

    def _org(self, request):
        org = getattr(request.user, "organization", None)
        if org is None:
            raise NotFound("No organization associated with this account.")
        return org

    def _resolve_range(self, request):
        date_from = _parse_date(request.query_params.get("date_from"), "date_from")
        date_to = _parse_date(request.query_params.get("date_to"), "date_to")
        range_key = request.query_params.get("date_range")
        date_from, date_to = resolve_date_range(range_key, date_from, date_to)
        return date_from, date_to

    def _export_format(self, request):
        fmt = (request.query_params.get("export") or "").lower()
        if fmt and fmt not in exporters.CONTENT_TYPES:
            raise ValidationError({"export": "Must be one of: pdf, xlsx, csv."})
        return fmt or None

    def export_or_json(self, request, *, data, sections, csv_columns=None, csv_rows=None, meta=None, date_from=None, date_to=None, filename_base=None, photo_path=None):
        fmt = self._export_format(request)
        if not fmt:
            return Response(data)

        org = self._org(request)
        label = range_label(request.query_params.get("date_range"), date_from, date_to)
        company_name = org.name
        # Letterhead fields (Reports Polish brief, Section 1/3/7). All
        # optional on Organization — a blank one is simply omitted by
        # exporters._company_lines, never faked.
        company_kwargs = {"company_address": org.address, "company_phone": org.phone, "company_email": org.email}
        # Settings module: document footer text is configurable
        # (Settings -> Printing -> "Document Footer Text", key
        # "documents.footer_text"); defaults to the original "Made by
        # Talha" if no override has been set for this org.
        footer_text = get_setting_value(org, "documents.footer_text")
        title = self.report_title
        base_name = filename_base or title
        # Logo fix (Issue 2): the same Organization.logo every other
        # branding consumer reads, resolved to a local file path since
        # reportlab/openpyxl embed images by opening a file, not a URL.
        # None (no logo uploaded, or file unreachable) is handled
        # identically to "no photo" below — the letterhead just omits it.
        logo_path = resolve_logo_path(org)

        if fmt == "pdf":
            buf = exporters.build_pdf(title=title, company_name=company_name, date_range_label=label, sections=sections, meta=meta, photo_path=photo_path, logo_path=logo_path, footer_text=footer_text, **company_kwargs)
        elif fmt == "xlsx":
            buf = exporters.build_xlsx(title=title, company_name=company_name, date_range_label=label, sections=sections, meta=meta, photo_path=photo_path, logo_path=logo_path, footer_text=footer_text, **company_kwargs)
        else:  # csv
            columns = csv_columns
            rows = csv_rows
            if columns is None:
                table_sections = [s for s in sections if "table" in s]
                if table_sections:
                    columns = table_sections[0]["table"]["columns"]
                    rows = table_sections[0]["table"]["rows"]
                else:
                    columns, rows = ["Metric", "Value"], []
                    for s in sections:
                        for k, v in s.get("kpis", []):
                            rows.append([k, v])
            buf = exporters.build_csv(title=title, company_name=company_name, date_range_label=label, columns=columns, rows=rows or [], meta=meta, footer_text=footer_text, **company_kwargs)

        response = HttpResponse(buf.getvalue(), content_type=exporters.CONTENT_TYPES[fmt])
        response["Content-Disposition"] = f'attachment; filename="{exporters.filename_for(base_name, fmt)}"'
        return response


# ---------------------------------------------------------------------------
# Organization letterhead info (for the frontend's print-only header —
# Reports Polish brief, Section 1: browser Print must also show the
# company letterhead, not just the exported PDF/Excel).
# ---------------------------------------------------------------------------

class OrganizationInfoView(ReportBaseView):
    required_permission_code = "reports.view"

    def get(self, request):
        org = self._org(request)
        return Response({
            "name": org.name,
            "address": org.address,
            "phone": org.phone,
            "email": org.email,
            "logo_url": resolve_logo_url(org, request),
        })


# ---------------------------------------------------------------------------
# Business Overview
# ---------------------------------------------------------------------------

class BusinessOverviewView(ReportBaseView):
    required_permission_code = "reports.view"
    report_title = "Business Overview"

    def get(self, request):
        org = self._org(request)
        date_from, date_to = self._resolve_range(request)
        data = services.get_business_overview(org, date_from, date_to)

        sections = [{"heading": "Business Overview", "kpis": [
            ("Total Sales", data["total_sales"]), ("Total Purchases", data["total_purchases"]),
            ("Sales Returns", data["sales_returns"]), ("Purchase Returns", data["purchase_returns"]),
            ("Net Sales", data["net_sales"]), ("Net Purchases", data["net_purchases"]),
            ("Customer Receivables", data["customer_receivables"]), ("Supplier Payables", data["supplier_payables"]),
            ("Employee Payables", data["employee_payables"]),
            ("Outstanding Loans (Receivable)", data["outstanding_loans_receivable"]),
            ("Outstanding Loans (Payable)", data["outstanding_loans_payable"]),
            ("Total Payments Received", data["total_payments_received"]), ("Total Payments Made", data["total_payments_made"]),
            ("Cash Received", data["cash_received"]), ("Cash Paid", data["cash_paid"]),
            ("Bank Received", data["bank_received"]), ("Bank Paid", data["bank_paid"]),
        ]}]
        return self.export_or_json(request, data=data, sections=sections, date_from=date_from, date_to=date_to, filename_base="Business_Overview")


# ---------------------------------------------------------------------------
# Sales Report
# ---------------------------------------------------------------------------

class SalesReportView(ReportBaseView):
    required_permission_code = "reports.view"
    report_title = "Sales Report"

    def get(self, request):
        org = self._org(request)
        date_from, date_to = self._resolve_range(request)
        q = request.query_params
        data = services.get_sales_report(
            org, date_from, date_to,
            customer_id=q.get("customer_id") or None, item_id=q.get("item_id") or None,
            status=q.get("status") or None, payment_status=q.get("payment_status") or None,
            payment_method=q.get("payment_method") or None,
        )
        s = data["summary"]
        sections = [
            {"heading": "Summary", "kpis": [
                ("Total Sales", s["total_sales"]), ("Number of Sales", s["number_of_sales"]),
                ("Paid", s["paid_sales"]), ("Partially Paid", s["partially_paid_sales"]),
                ("Unpaid", s["unpaid_sales"]), ("Overdue", s["overdue_sales"]),
                ("Sales Returns", s["sales_returns"]), ("Returned Amount", s["returned_amount"]),
                ("Net Sales", s["net_sales"]),
            ]},
            {"heading": "Sales Register", "table": {
                "columns": ["Sale #", "Date", "Customer", "Items", "Total", "Paid", "Outstanding", "Status", "Payment Status"],
                "rows": [[r["sale_number"], r["date"], r["customer"], r["items"], r["total"], r["paid"], r["outstanding"], r["status"], r["payment_status"]] for r in data["register"]],
            }},
        ]
        return self.export_or_json(request, data=data, sections=sections, date_from=date_from, date_to=date_to, filename_base="Sales_Report")


# ---------------------------------------------------------------------------
# Purchase Report
# ---------------------------------------------------------------------------

class PurchaseReportView(ReportBaseView):
    required_permission_code = "reports.view"
    report_title = "Purchase Report"

    def get(self, request):
        org = self._org(request)
        date_from, date_to = self._resolve_range(request)
        q = request.query_params
        data = services.get_purchase_report(
            org, date_from, date_to,
            supplier_id=q.get("supplier_id") or None, item_id=q.get("item_id") or None,
            status=q.get("status") or None, payment_status=q.get("payment_status") or None,
            payment_method=q.get("payment_method") or None,
        )
        s = data["summary"]
        sections = [
            {"heading": "Summary", "kpis": [
                ("Total Purchases", s["total_purchases"]), ("Number of Purchases", s["number_of_purchases"]),
                ("Paid", s["paid_purchases"]), ("Partially Paid", s["partially_paid_purchases"]),
                ("Unpaid", s["unpaid_purchases"]), ("Outstanding Payable", s["outstanding_supplier_payable"]),
                ("Purchase Returns", s["purchase_returns"]), ("Returned Amount", s["returned_amount"]),
                ("Net Purchases", s["net_purchases"]),
            ]},
            {"heading": "Purchase Register", "table": {
                "columns": ["Purchase #", "Date", "Supplier", "Items", "Total", "Paid", "Outstanding", "Status", "Payment Status"],
                "rows": [[r["purchase_number"], r["date"], r["supplier"], r["items"], r["total"], r["paid"], r["outstanding"], r["status"], r["payment_status"]] for r in data["register"]],
            }},
        ]
        return self.export_or_json(request, data=data, sections=sections, date_from=date_from, date_to=date_to, filename_base="Purchase_Report")


# ---------------------------------------------------------------------------
# Inventory Report
# ---------------------------------------------------------------------------

class InventoryReportView(ReportBaseView):
    required_permission_code = "reports.view"
    report_title = "Inventory Report"

    def get(self, request):
        org = self._org(request)
        q = request.query_params
        data = services.get_inventory_report(
            org, warehouse_id=q.get("warehouse_id") or None, category_id=q.get("category_id") or None,
            low_stock_only=q.get("low_stock_only") == "true",
        )
        s = data["summary"]
        sections = [
            {"heading": "Summary", "kpis": [
                ("Current Stock Quantity", s["current_stock_quantity"]), ("Stock Value", s["stock_value"]),
                ("Total Items", s["total_items"]), ("Low Stock Items", s["low_stock_count"]),
                ("Out of Stock Items", s["out_of_stock_count"]),
            ]},
            {"heading": "Inventory Valuation", "table": {
                "columns": ["Item Code", "Item", "Unit", "Quantity", "Purchase Price", "Selling Price", "Value"],
                "rows": [[r["item_code"], r["item"], r["unit"], r["quantity"], r["purchase_price"], r["selling_price"], r["value"]] for r in data["valuation"]],
            }},
        ]
        return self.export_or_json(request, data=data, sections=sections, filename_base="Inventory_Report")


class StockMovementReportView(ReportBaseView):
    required_permission_code = "reports.view"
    report_title = "Stock Movement Report"

    def get(self, request):
        org = self._org(request)
        date_from, date_to = self._resolve_range(request)
        q = request.query_params
        data = services.get_stock_movement_report(org, date_from, date_to, item_id=q.get("item_id") or None, warehouse_id=q.get("warehouse_id") or None)
        sections = [{"heading": "Stock Movement", "table": {
            "columns": ["Item Code", "Item", "Unit", "Opening", "Purchased", "Sold", "Returned", "Adjusted", "Transferred", "Closing"],
            "rows": [[r["item_code"], r["item"], r["unit"], r["opening_quantity"], r["purchased_quantity"], r["sold_quantity"],
                      r["returned_quantity"], r["adjusted_quantity"], r["transferred_quantity"], r["closing_quantity"]] for r in data["rows"]],
        }}]
        return self.export_or_json(request, data=data, sections=sections, date_from=date_from, date_to=date_to, filename_base="Stock_Movement_Report")


# ---------------------------------------------------------------------------
# Employee Report
# ---------------------------------------------------------------------------

class EmployeeReportView(ReportBaseView):
    required_permission_code = "reports.employee.view"
    report_title = "Employee Report"

    def get(self, request):
        org = self._org(request)
        date_from, date_to = self._resolve_range(request)
        q = request.query_params
        data = services.get_employee_report(org, date_from, date_to, employee_id=q.get("employee_id") or None, department_id=q.get("department_id") or None)
        s = data["summary"]
        sections = [
            {"heading": "Summary", "kpis": [
                ("Employees", s["employee_count"]), ("Total Earned", s["total_earned"]),
                ("Total Paid", s["total_paid"]), ("Advances Given", s["total_advances_given"]),
                ("Outstanding Advances", s["outstanding_advance_total"]), ("Bonuses", s["total_bonuses"]),
                ("Overtime", s["total_overtime"]), ("Fines", s["total_fines"]), ("Deductions", s["total_deductions"]),
            ]},
            {"heading": "Employee Salary Statement", "table": {
                "columns": ["Emp Code", "Employee", "Department", "Earned", "Paid", "Advances", "Outstanding Advance", "Deductions", "Current Payable"],
                "rows": [[r["employee_code"], r["employee"], r["department"], r["total_earned"], r["total_paid"], r["total_advances"],
                          r["outstanding_advance"], r["total_deductions"], r["current_payable"]] for r in data["employee_statements"]],
            }},
        ]
        return self.export_or_json(request, data=data, sections=sections, date_from=date_from, date_to=date_to, filename_base="Employee_Report")


# ---------------------------------------------------------------------------
# Khata Report
# ---------------------------------------------------------------------------

class KhataReportView(ReportBaseView):
    required_permission_code = "reports.financial.view"
    report_title = "Khata Report"

    def get(self, request):
        org = self._org(request)
        date_from, date_to = self._resolve_range(request)
        q = request.query_params
        data = services.get_khata_report(org, date_from, date_to, transaction_type=q.get("transaction_type") or None)
        s = data["summary"]
        sections = [
            {"heading": "Summary", "kpis": [
                ("Customer Receivable", s["customer_receivable"]), ("Supplier Payable", s["supplier_payable"]),
                ("Employee Outstanding", s["employee_outstanding"]), ("Loan Receivable", s["loan_receivable"]),
                ("Loan Payable", s["loan_payable"]),
            ]},
            {"heading": "Customer Receivables", "table": {
                "columns": ["Customer", "Code", "Outstanding Balance"],
                "rows": [[r["customer"], r["customer_code"], r["outstanding_balance"]] for r in data["customer_receivables"]],
            }},
            {"heading": "Supplier Payables", "table": {
                "columns": ["Supplier", "Code", "Outstanding Payable"],
                "rows": [[r["supplier"], r["supplier_code"], r["outstanding_payable"]] for r in data["supplier_payables"]],
            }},
            {"heading": "Employee Payables", "table": {
                "columns": ["Employee", "Code", "Outstanding Balance"],
                "rows": [[r["employee"], r["employee_code"], r["outstanding_balance"]] for r in data["employee_payables"]],
            }},
            {"heading": "Loans", "table": {
                "columns": ["Loan #", "Counterparty", "Direction", "Principal", "Paid", "Remaining", "Status", "Due Date"],
                "rows": [[r["loan_number"], r["counterparty"], r["direction"], r["principal"], r["paid"], r["remaining"], r["status"], r["due_date"]] for r in data["loans"]],
            }},
            {"heading": "Transaction Ledger — Adjustments", "table": {
                "columns": ["Date", "Type", "Party", "Amount", "Reason", "Reference"],
                "rows": [[r["date"], r["type"], r["party"], r["amount"], r["reason"], r["reference"]] for r in data["adjustments"]],
            }},
        ]
        return self.export_or_json(request, data=data, sections=sections, date_from=date_from, date_to=date_to, filename_base="Khata_Report")


# ---------------------------------------------------------------------------
# Payment Report
# ---------------------------------------------------------------------------

class PaymentReportView(ReportBaseView):
    required_permission_code = "reports.financial.view"
    report_title = "Payment Report"

    def get(self, request):
        org = self._org(request)
        date_from, date_to = self._resolve_range(request)
        q = request.query_params
        data = services.get_payment_report(org, date_from, date_to, method=q.get("method") or None, entity_type=q.get("entity_type") or None)
        s = data["summary"]
        sections = [
            {"heading": "Summary", "kpis": [
                ("Total Received", s["total_received"]), ("Total Made", s["total_made"]),
                ("Cash Total", s["cash_total"]), ("Bank Total", s["bank_total"]),
            ]},
            {"heading": "Payments", "table": {
                "columns": ["Date", "Reference", "Entity", "Type", "Amount", "Method", "Notes"],
                "rows": [[r["date"], r["reference"], r["entity"], r["type"], r["amount"], r["method"], r["notes"]] for r in data["rows"]],
            }},
        ]
        return self.export_or_json(request, data=data, sections=sections, date_from=date_from, date_to=date_to, filename_base="Payment_Report")


# ---------------------------------------------------------------------------
# Returns & Adjustments Report
# ---------------------------------------------------------------------------

class ReturnsAdjustmentsReportView(ReportBaseView):
    required_permission_code = "reports.view"
    report_title = "Returns & Adjustments Report"

    def get(self, request):
        org = self._org(request)
        date_from, date_to = self._resolve_range(request)
        data = services.get_returns_adjustments_report(org, date_from, date_to)
        s = data["summary"]
        sections = [
            {"heading": "Summary", "kpis": [
                ("Sales Returns Total", s["sales_returns_total"]), ("Purchase Returns Total", s["purchase_returns_total"]),
                ("Adjustments Total", s["adjustments_total"]),
            ]},
            {"heading": "Sales Returns", "table": {
                "columns": ["Return #", "Date", "Customer", "Items", "Quantity", "Amount", "Reason", "Status"],
                "rows": [[r["return_number"], r["date"], r["customer"], r["items"], r["quantity"], r["amount"], r["reason"], r["status"]] for r in data["sales_returns"]],
            }},
            {"heading": "Purchase Returns", "table": {
                "columns": ["Return #", "Date", "Supplier", "Items", "Quantity", "Amount", "Reason", "Status"],
                "rows": [[r["return_number"], r["date"], r["supplier"], r["items"], r["quantity"], r["amount"], r["reason"], r["status"]] for r in data["purchase_returns"]],
            }},
            {"heading": "Adjustments", "table": {
                "columns": ["Date", "Type", "Entity", "Amount", "Reason", "Created By", "Status"],
                "rows": [[r["date"], r["type"], r["entity"], r["amount"], r["reason"], r["created_by"], r["status"]] for r in data["adjustments"]],
            }},
        ]
        return self.export_or_json(request, data=data, sections=sections, date_from=date_from, date_to=date_to, filename_base="Returns_Adjustments_Report")


# ---------------------------------------------------------------------------
# 11-13. Customer / Supplier / Employee Statements
# ---------------------------------------------------------------------------

class _StatementBaseView(ReportBaseView):
    required_permission_code = "reports.financial.view"

    def _statement_sections(self, statement, party_label, closing_label_key="closing_balance_label", debit_credit=True):
        rows = statement["rows"]
        if debit_credit:
            table_rows = [[r["date"], r["type"], r["reference"], r["description"], r["debit"], r["credit"], r["balance"]] for r in rows]
            columns = ["Date", "Type", "Reference", "Description", "Debit", "Credit", "Balance"]
        else:
            table_rows = [[r["date"], r["type"], r["reference"], r["description"], r["debit"], r["credit"], r["balance"]] for r in rows]
            columns = ["Date", "Type", "Reference", "Description", "Debit", "Credit", "Balance"]
        return [
            {"heading": "Statement", "kpis": [
                ("Closing Balance", statement["closing_balance"]),
                ("Status", statement.get(closing_label_key, "")),
            ]},
            {"heading": "Transactions", "table": {"columns": columns, "rows": table_rows}},
        ]


class CustomerStatementReportView(_StatementBaseView):
    report_title = "Customer Statement"

    def get(self, request, customer_id):
        from apps.customers.models import Customer
        from apps.khata.services import get_customer_statement

        org = self._org(request)
        try:
            customer = Customer.objects.get(pk=customer_id, organization=org, is_deleted=False)
        except Customer.DoesNotExist:
            raise NotFound("Customer not found.")

        date_from, date_to = self._resolve_range(request)
        statement = get_customer_statement(customer, date_from, date_to)
        sections = self._statement_sections(statement, customer.name)
        meta = [("Customer", customer.name), ("Customer Code", customer.customer_code), ("Phone", customer.phone)]
        return self.export_or_json(
            request, data=statement, sections=sections, meta=meta,
            date_from=date_from, date_to=date_to, filename_base=f"Customer_Statement_{customer.customer_code}",
        )


class SupplierStatementReportView(_StatementBaseView):
    report_title = "Supplier Statement"

    def get(self, request, supplier_id):
        from apps.suppliers.models import Supplier
        from apps.khata.services import get_supplier_statement

        org = self._org(request)
        try:
            supplier = Supplier.objects.get(pk=supplier_id, organization=org, is_deleted=False)
        except Supplier.DoesNotExist:
            raise NotFound("Supplier not found.")

        date_from, date_to = self._resolve_range(request)
        statement = get_supplier_statement(supplier, date_from, date_to)
        sections = self._statement_sections(statement, supplier.company_name)
        meta = [("Supplier", supplier.company_name), ("Supplier Code", supplier.supplier_code)]
        return self.export_or_json(
            request, data=statement, sections=sections, meta=meta,
            date_from=date_from, date_to=date_to, filename_base=f"Supplier_Statement_{supplier.supplier_code}",
        )


class EmployeeStatementReportView(_StatementBaseView):
    report_title = "Employee Salary Statement"
    required_permission_code = "reports.employee.view"

    def get(self, request, employee_id):
        from apps.employees.models import Employee

        org = self._org(request)
        try:
            employee = Employee.objects.get(pk=employee_id, organization=org, is_deleted=False)
        except Employee.DoesNotExist:
            raise NotFound("Employee not found.")

        date_from, date_to = self._resolve_range(request)
        statement = services.get_employee_statement_for_reports(employee, date_from, date_to)

        kpis = [
            ("Closing Balance", statement["closing_balance"]),
            ("Status", statement.get("closing_balance_label", "")),
            ("Outstanding Advance", employee.outstanding_advance_total),
        ]

        if statement["detail_level"] == "daily":
            # Short period (<=31 days): full day-by-day transaction detail
            # (Reports Polish brief, Section 5A).
            sections = [
                {"heading": "Statement", "kpis": kpis},
                {"heading": "Daily Transactions", "table": {
                    "columns": ["Date", "Type", "Reference", "Description", "Debit", "Credit", "Balance"],
                    "rows": [[r["date"], r["type"], r["reference"], r["description"], r["debit"], r["credit"], r["balance"]] for r in statement["rows"]],
                }},
            ]
        else:
            # Long period (>31 days): month-by-month aggregation instead of
            # thousands of daily rows, with every financial category
            # preserved (Reports Polish brief, Sections 5B-6).
            sections = [
                {"heading": "Statement", "kpis": kpis},
                {"heading": "Monthly Summary", "table": {
                    "columns": ["Month", "Total Earnings", "Salary/Wage Payments", "Advances", "Bonuses", "Overtime", "Fines", "Deductions", "Adjustments", "Closing Balance"],
                    "rows": [[
                        m["month"], m["total_earnings"], m["salary_payments"], m["advances"], m["bonuses"],
                        m["overtime"], m["fines"], m["deductions"], m["adjustments"], m["closing_balance"],
                    ] for m in statement["monthly_rows"]],
                }},
            ]

        # Employee's own profile photo on their individual statement only
        # (Reports Polish brief, Section 4). Missing/no photo never breaks
        # the report — exporters.py's photo handling is already
        # try/except-wrapped and simply skips it.
        photo_path = None
        try:
            if employee.photo and os.path.isfile(employee.photo.path):
                photo_path = employee.photo.path
        except Exception:
            # Any storage backend quirk (e.g. non-local storage where
            # .path isn't supported) must never break the statement
            # (Reports Polish brief Section 4: "Do NOT break the report
            # if the employee has no image").
            photo_path = None

        meta = [("Employee", employee.full_name), ("Employee ID", employee.employee_code)]
        return self.export_or_json(
            request, data=statement, sections=sections, meta=meta, photo_path=photo_path,
            date_from=date_from, date_to=date_to, filename_base=f"Employee_Statement_{employee.employee_code}",
        )
