import json
from datetime import date
from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Count, Q, Sum
from django.utils import timezone
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response

from apps.core.models import AuditLog
from apps.core.pagination import StandardResultsPagination
from apps.core.permissions import HasPermissionCode, IsSameOrganization
from apps.core.views import OrgScopedQuerysetMixin

from . import services
from .models import (
    Attendance,
    Department,
    Designation,
    Employee,
    EmployeeAdvance,
    EmployeeDocument,
    EmployeeLedgerEntry,
)
from .serializers import (
    AttendanceSerializer,
    CancelLedgerEntrySerializer,
    DepartmentSerializer,
    DesignationSerializer,
    EmployeeAdvanceSerializer,
    EmployeeDocumentSerializer,
    EmployeeLedgerEntrySerializer,
    EmployeeListSerializer,
    EmployeeSerializer,
    RecordAdvanceSerializer,
    RecordCreditSerializer,
    RecordSalaryPaymentSerializer,
)


def _translate(exc):
    """django.core.exceptions.ValidationError (raised throughout
    apps.employees.services, matching apps.purchases.services'
    convention) isn't directly renderable by DRF — convert it to the DRF
    flavor, same helper as apps.sales.views._translate."""
    if isinstance(exc, DjangoValidationError):
        detail = exc.message_dict if hasattr(exc, "message_dict") else exc.messages
        return DRFValidationError(detail)
    return exc


def _snapshot(serializer_class, instance):
    """Same JSON-safe-snapshot helper as apps.customers.views._snapshot —
    routes the instance through the module's own serializer + DRF's
    JSONRenderer so UUID/Decimal/date fields land in AuditLog.after_value
    the same way the API already renders them, instead of a second,
    possibly-inconsistent encoder."""
    return json.loads(JSONRenderer().render(serializer_class(instance).data))


def _write_audit_log(request, action_type, entity_table, instance, serializer_class, before_value=None):
    """Writes into the existing, shared AuditLog table (apps.core.models),
    same pattern as apps.customers.views._write_audit_log — not a new
    logging mechanism."""
    AuditLog.objects.create(
        organization_id=request.user.organization_id,
        actor=request.user,
        action_type=action_type,
        entity_table=entity_table,
        entity_id=instance.id,
        before_value=before_value,
        after_value=_snapshot(serializer_class, instance),
        ip_address=request.META.get("REMOTE_ADDR"),
    )


class DepartmentViewSet(OrgScopedQuerysetMixin, viewsets.ModelViewSet):
    """Simple department lookup CRUD — gated by the Employees module's own
    permission codes (department create/edit/deactivate is still an
    "employee.*" concern, same as how apps.suppliers.views'
    MaterialCategoryViewSet/SupplierCategoryViewSet reuse `supplier.*`
    codes rather than inventing a separate lookup-table permission)."""

    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    pagination_class = StandardResultsPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["name", "description"]
    ordering_fields = ["name", "created_at"]
    ordering = ["name"]

    permission_code_map = {
        "list": "employee.view",
        "retrieve": "employee.view",
        "create": "employee.create",
        "update": "employee.update",
        "partial_update": "employee.update",
        "destroy": "employee.update",
    }

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.action == "list":
            is_active = self.request.query_params.get("is_active")
            if is_active is not None:
                queryset = queryset.filter(is_active=is_active.lower() in ("true", "1"))
        return queryset

    def perform_create(self, serializer):
        serializer.save(organization_id=self.request.user.organization_id)

    def perform_destroy(self, instance):
        # "Deactivate" per the module brief — never a real DELETE, since
        # employees may already point at this department (see model
        # docstring). destroy is mapped to employee.update above, not
        # employee.delete, because this isn't an archive of a record with
        # its own history, just flipping a lookup's visibility.
        instance.is_active = False
        instance.save(update_fields=["is_active", "updated_at"])

    def update(self, request, *args, **kwargs):
        response = super().update(request, *args, **kwargs)
        return response


class DesignationViewSet(OrgScopedQuerysetMixin, viewsets.ModelViewSet):
    """Simple designation/job-role lookup CRUD — same shape as
    DepartmentViewSet above."""

    queryset = Designation.objects.all()
    serializer_class = DesignationSerializer
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    pagination_class = StandardResultsPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["name", "description"]
    ordering_fields = ["name", "created_at"]
    ordering = ["name"]

    permission_code_map = {
        "list": "employee.view",
        "retrieve": "employee.view",
        "create": "employee.create",
        "update": "employee.update",
        "partial_update": "employee.update",
        "destroy": "employee.update",
    }

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.action == "list":
            is_active = self.request.query_params.get("is_active")
            if is_active is not None:
                queryset = queryset.filter(is_active=is_active.lower() in ("true", "1"))
        return queryset

    def perform_create(self, serializer):
        serializer.save(organization_id=self.request.user.organization_id)

    def perform_destroy(self, instance):
        instance.is_active = False
        instance.save(update_fields=["is_active", "updated_at"])


class EmployeeViewSet(OrgScopedQuerysetMixin, viewsets.ModelViewSet):
    """
    Employees module — mirrors apps.customers.views.CustomerViewSet:
    archive/restore instead of hard delete, org-scoping via
    OrgScopedQuerysetMixin + IsSameOrganization, permission codes via
    HasPermissionCode + permission_code_map, activity trail via the
    shared AuditLog table.

    GET    /api/v1/employees/employees/            list (search, filter, sort, paginate)
    POST   /api/v1/employees/employees/             create
    GET    /api/v1/employees/employees/{id}/        retrieve (detail page)
    PUT    /api/v1/employees/employees/{id}/        update
    PATCH  /api/v1/employees/employees/{id}/        partial update
    DELETE /api/v1/employees/employees/{id}/        archive (soft delete)
    POST   /api/v1/employees/employees/{id}/restore/  un-archive

    Query params on list:
      ?search=                    matches code / name / mobile / cnic / city
      ?department=<uuid>
      ?designation=<uuid>
      ?status=active|inactive
      ?employment_type=full_time|part_time|contract
      ?archived=true|false|all    (default: false — excludes archived rows)
      ?ordering=full_name,-created_at
    """

    queryset = Employee.objects.select_related(
        "organization", "department", "designation", "supervisor", "created_by"
    ).all()
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    pagination_class = StandardResultsPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["employee_code", "full_name", "mobile", "cnic", "city"]
    ordering_fields = ["full_name", "employee_code", "joining_date", "created_at"]
    ordering = ["full_name"]

    permission_code_map = {
        "list": "employee.view",
        "retrieve": "employee.view",
        "create": "employee.create",
        "update": "employee.update",
        "partial_update": "employee.update",
        "destroy": "employee.delete",
        "restore": "employee.delete",
        "recent_attendance": "employee.view",
        "khata": "employee.salary.view",
    }

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == "list":
            return EmployeeListSerializer
        return EmployeeSerializer

    def get_queryset(self):
        queryset = super().get_queryset()

        if self.action != "list":
            return queryset

        archived_param = self.request.query_params.get("archived", "false")
        if archived_param == "true":
            queryset = queryset.filter(is_deleted=True)
        elif archived_param == "all":
            pass
        else:
            queryset = queryset.filter(is_deleted=False)

        department = self.request.query_params.get("department")
        if department:
            queryset = queryset.filter(department_id=department)

        designation = self.request.query_params.get("designation")
        if designation:
            queryset = queryset.filter(designation_id=designation)

        status_param = self.request.query_params.get("status")
        valid_statuses = {choice for choice, _ in Employee.STATUS_CHOICES}
        if status_param in valid_statuses:
            queryset = queryset.filter(status=status_param)

        employment_type = self.request.query_params.get("employment_type")
        valid_types = {choice for choice, _ in Employee.EMPLOYMENT_TYPE_CHOICES}
        if employment_type in valid_types:
            queryset = queryset.filter(employment_type=employment_type)

        # Salary/Khata list filters (module brief Section 12).
        payment_frequency = self.request.query_params.get("payment_frequency")
        valid_frequencies = {choice for choice, _ in Employee.PAYMENT_FREQUENCY_CHOICES}
        if payment_frequency in valid_frequencies:
            queryset = queryset.filter(payment_frequency=payment_frequency)

        has_advance = self.request.query_params.get("has_advance")
        if has_advance == "true":
            queryset = queryset.filter(outstanding_advance_total__gt=0)
        elif has_advance == "false":
            queryset = queryset.filter(outstanding_advance_total=0)

        return queryset

    def perform_create(self, serializer):
        instance = serializer.save(
            organization_id=self.request.user.organization_id,
            created_by=self.request.user,
        )
        _write_audit_log(self.request, AuditLog.ACTION_CREATE, "employees", instance, EmployeeSerializer)

    def perform_update(self, serializer):
        before = _snapshot(EmployeeSerializer, serializer.instance)
        instance = serializer.save()
        _write_audit_log(
            self.request, AuditLog.ACTION_UPDATE, "employees", instance, EmployeeSerializer, before_value=before
        )

    def perform_destroy(self, instance):
        # Archive, not a real DELETE — Attendance rows and any future
        # Purchase/Sales `created_by`/`handled_by` references must keep
        # pointing at a real Employee row (see Employee model docstring).
        before = _snapshot(EmployeeSerializer, instance)
        instance.soft_delete(user=self.request.user)
        _write_audit_log(
            self.request, AuditLog.ACTION_UPDATE, "employees", instance, EmployeeSerializer, before_value=before
        )

    @action(detail=True, methods=["post"])
    def restore(self, request, pk=None):
        instance = self.get_object()
        before = _snapshot(EmployeeSerializer, instance)
        instance.is_deleted = False
        instance.deleted_at = None
        instance.deleted_by = None
        instance.save(update_fields=["is_deleted", "deleted_at", "deleted_by"])
        _write_audit_log(
            request, AuditLog.ACTION_UPDATE, "employees", instance, EmployeeSerializer, before_value=before
        )
        return Response(EmployeeSerializer(instance).data, status=status.HTTP_200_OK)

    @action(detail=True, methods=["get"])
    def recent_attendance(self, request, pk=None):
        """Last 15 attendance rows for this employee — backs the Employee
        Detail page's "Recent Attendance" panel without a second round
        trip through the full AttendanceViewSet list endpoint."""
        instance = self.get_object()
        records = instance.attendance_records.all().order_by("-date")[:15]
        return Response(AttendanceSerializer(records, many=True).data)

    @action(detail=True, methods=["get"])
    def khata(self, request, pk=None):
        """
        Employee Khata detail page (module brief Section 13): payment
        arrangement + running balances up top, full ledger history
        below. Supports the same ?date_after=/?date_before=/?entry_type=
        /?payment_method= filters as EmployeeLedgerEntryViewSet.list, so
        the frontend can reuse one query-building helper for both.
        """
        employee = self.get_object()
        entries = EmployeeLedgerEntry.objects.filter(employee=employee).select_related("recorded_by")

        date_after = request.query_params.get("date_after")
        if date_after:
            entries = entries.filter(transaction_date__gte=date_after)
        date_before = request.query_params.get("date_before")
        if date_before:
            entries = entries.filter(transaction_date__lte=date_before)
        entry_type = request.query_params.get("entry_type")
        if entry_type:
            entries = entries.filter(entry_type=entry_type)
        payment_method = request.query_params.get("payment_method")
        if payment_method:
            entries = entries.filter(payment_method=payment_method)

        paginator = StandardResultsPagination()
        page = paginator.paginate_queryset(entries, request, view=self)
        entries_data = EmployeeLedgerEntrySerializer(page, many=True).data
        paginated_entries = paginator.get_paginated_response(entries_data).data

        advances = EmployeeAdvance.objects.filter(employee=employee).order_by("-advance_date", "-created_at")

        return Response(
            {
                "employee": EmployeeSerializer(employee).data,
                "advances": EmployeeAdvanceSerializer(advances, many=True).data,
                "entries": paginated_entries,
            }
        )


class EmployeeDocumentViewSet(OrgScopedQuerysetMixin, viewsets.ModelViewSet):
    """Basic employee document attachments — same shape/rationale as
    apps.suppliers.views' SupplierDocumentViewSet. Not a document
    management system, just CNIC copy / contract / other, filterable by
    ?employee=<uuid> for the Employee Detail page's Documents panel."""

    queryset = EmployeeDocument.objects.select_related("employee", "uploaded_by").all()
    serializer_class = EmployeeDocumentSerializer
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    pagination_class = StandardResultsPagination
    filter_backends = [filters.OrderingFilter]
    ordering = ["-created_at"]

    permission_code_map = {
        "list": "employee.view",
        "retrieve": "employee.view",
        "create": "employee.update",
        "update": "employee.update",
        "partial_update": "employee.update",
        "destroy": "employee.update",
    }

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

    def get_queryset(self):
        queryset = super().get_queryset()
        employee = self.request.query_params.get("employee")
        if employee:
            queryset = queryset.filter(employee_id=employee)
        return queryset

    def perform_create(self, serializer):
        serializer.save(
            organization_id=self.request.user.organization_id,
            uploaded_by=self.request.user,
        )


class AttendanceViewSet(OrgScopedQuerysetMixin, viewsets.ModelViewSet):
    """
    Basic daily attendance — one row per employee per day (see
    Attendance model docstring for why status is set directly rather than
    derived).

    Query params on list:
      ?employee=<uuid>
      ?date=YYYY-MM-DD             single day (used by the Attendance dashboard)
      ?date_after=YYYY-MM-DD       inclusive range start (Attendance History)
      ?date_before=YYYY-MM-DD      inclusive range end
      ?status=present|late|absent|half_day|leave
      ?department=<uuid>
      ?search=                     employee name / code
      ?ordering=-date
    """

    queryset = Attendance.objects.select_related(
        "organization", "employee", "employee__department", "created_by"
    ).all()
    serializer_class = AttendanceSerializer
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    pagination_class = StandardResultsPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["employee__full_name", "employee__employee_code"]
    ordering_fields = ["date", "created_at"]
    ordering = ["-date"]

    permission_code_map = {
        "list": "attendance.view",
        "retrieve": "attendance.view",
        "create": "attendance.create",
        "update": "attendance.update",
        "partial_update": "attendance.update",
        "destroy": "attendance.delete",
        "today_summary": "attendance.view",
        "history_stats": "attendance.view",
    }

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

    def get_queryset(self):
        queryset = super().get_queryset()

        employee = self.request.query_params.get("employee")
        if employee:
            queryset = queryset.filter(employee_id=employee)

        department = self.request.query_params.get("department")
        if department:
            queryset = queryset.filter(employee__department_id=department)

        exact_date = self.request.query_params.get("date")
        if exact_date:
            queryset = queryset.filter(date=exact_date)

        date_after = self.request.query_params.get("date_after")
        if date_after:
            queryset = queryset.filter(date__gte=date_after)

        date_before = self.request.query_params.get("date_before")
        if date_before:
            queryset = queryset.filter(date__lte=date_before)

        status_param = self.request.query_params.get("status")
        valid_statuses = {choice for choice, _ in Attendance.STATUS_CHOICES}
        if status_param in valid_statuses:
            queryset = queryset.filter(status=status_param)

        return queryset

    def perform_create(self, serializer):
        instance = serializer.save(
            organization_id=self.request.user.organization_id,
            created_by=self.request.user,
        )
        _write_audit_log(self.request, AuditLog.ACTION_CREATE, "employee_attendance", instance, AttendanceSerializer)

    def perform_update(self, serializer):
        before = _snapshot(AttendanceSerializer, serializer.instance)
        instance = serializer.save()
        _write_audit_log(
            self.request,
            AuditLog.ACTION_UPDATE,
            "employee_attendance",
            instance,
            AttendanceSerializer,
            before_value=before,
        )

    @action(detail=False, methods=["get"], url_path="today-summary")
    def today_summary(self, request):
        """
        Backs the Attendance dashboard: today's (or ?date=) counts plus
        the per-employee table of who's checked in, late, or hasn't shown
        up. Active employees with no attendance row yet for the day are
        reported separately as `not_marked` rather than silently folded
        into `absent` — a manager marks absence explicitly.
        """
        target_date_param = request.query_params.get("date")
        target_date = target_date_param or date.today().isoformat()

        org_id = request.user.organization_id
        active_employees = Employee.objects.filter(
            organization_id=org_id, is_deleted=False, status=Employee.ACTIVE
        ).select_related("department", "designation")

        records = {
            row.employee_id: row
            for row in Attendance.objects.filter(organization_id=org_id, date=target_date).select_related(
                "employee"
            )
        }

        counts = {choice: 0 for choice, _ in Attendance.STATUS_CHOICES}
        rows = []
        not_marked = 0
        for employee in active_employees:
            record = records.get(employee.id)
            if record:
                counts[record.status] = counts.get(record.status, 0) + 1
                rows.append(
                    {
                        "employee_id": str(employee.id),
                        "employee_code": employee.employee_code,
                        "employee_name": employee.full_name,
                        "department": employee.department.name if employee.department else None,
                        "check_in": record.check_in,
                        "check_out": record.check_out,
                        "status": record.status,
                        "status_display": record.get_status_display(),
                        "attendance_id": str(record.id),
                    }
                )
            else:
                not_marked += 1
                rows.append(
                    {
                        "employee_id": str(employee.id),
                        "employee_code": employee.employee_code,
                        "employee_name": employee.full_name,
                        "department": employee.department.name if employee.department else None,
                        "check_in": None,
                        "check_out": None,
                        "status": None,
                        "status_display": "Not marked",
                        "attendance_id": None,
                    }
                )

        return Response(
            {
                "date": target_date,
                "total_employees": active_employees.count(),
                "present": counts.get(Attendance.PRESENT, 0),
                "late": counts.get(Attendance.LATE, 0),
                "absent": counts.get(Attendance.ABSENT, 0),
                "half_day": counts.get(Attendance.HALF_DAY, 0),
                "on_leave": counts.get(Attendance.LEAVE, 0),
                "not_marked": not_marked,
                "employees": rows,
            }
        )

    @action(detail=False, methods=["get"], url_path="history-stats")
    def history_stats(self, request):
        """
        Monthly-style statistics for one employee over a date range —
        backs Attendance History's "Days present / late / absent / half
        days / leave days" summary. Requires ?employee= and accepts the
        same ?date_after=/?date_before= the list endpoint uses.
        """
        employee_id = request.query_params.get("employee")
        if not employee_id:
            return Response({"detail": "employee is required."}, status=status.HTTP_400_BAD_REQUEST)

        queryset = self.filter_queryset(self.get_queryset()).filter(employee_id=employee_id)
        counts = {choice: 0 for choice, _ in Attendance.STATUS_CHOICES}
        for row in queryset.values_list("status", flat=True):
            counts[row] = counts.get(row, 0) + 1

        return Response(
            {
                "employee": employee_id,
                "present": counts.get(Attendance.PRESENT, 0),
                "late": counts.get(Attendance.LATE, 0),
                "absent": counts.get(Attendance.ABSENT, 0),
                "half_day": counts.get(Attendance.HALF_DAY, 0),
                "leave": counts.get(Attendance.LEAVE, 0),
                "total_records": queryset.count(),
            }
        )


class EmployeeAdvanceViewSet(OrgScopedQuerysetMixin, viewsets.ReadOnlyModelViewSet):
    """
    Advances are created/cancelled through dedicated actions (routed
    through apps.employees.services) rather than plain
    ModelViewSet.create/destroy, so Employee.current_balance /
    outstanding_advance_total always stay in sync — same reasoning as
    apps.purchases.views not exposing a plain PurchasePaymentViewSet.create.

    GET    /api/v1/employees/advances/                  list
    GET    /api/v1/employees/advances/{id}/              retrieve
    POST   /api/v1/employees/advances/record/             record a new advance
    POST   /api/v1/employees/advances/{id}/cancel/         cancel (only if untouched)

    Query params on list:
      ?employee=<uuid>
      ?status=outstanding|partially_settled|settled|cancelled
      ?date_after=/?date_before=
    """

    queryset = EmployeeAdvance.objects.select_related("employee", "recorded_by").all()
    serializer_class = EmployeeAdvanceSerializer
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    pagination_class = StandardResultsPagination
    filter_backends = [filters.OrderingFilter]
    ordering = ["-advance_date"]

    permission_code_map = {
        "list": "employee.salary.view",
        "retrieve": "employee.salary.view",
        "record": "employee.salary.advance",
        "cancel": "employee.salary.update",
    }

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

    def get_queryset(self):
        queryset = super().get_queryset()
        employee = self.request.query_params.get("employee")
        if employee:
            queryset = queryset.filter(employee_id=employee)
        status_param = self.request.query_params.get("status")
        valid_statuses = {choice for choice, _ in EmployeeAdvance.STATUS_CHOICES}
        if status_param in valid_statuses:
            queryset = queryset.filter(status=status_param)
        date_after = self.request.query_params.get("date_after")
        if date_after:
            queryset = queryset.filter(advance_date__gte=date_after)
        date_before = self.request.query_params.get("date_before")
        if date_before:
            queryset = queryset.filter(advance_date__lte=date_before)
        return queryset

    @action(detail=False, methods=["post"])
    def record(self, request):
        serializer = RecordAdvanceSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            advance, entry = services.record_advance(
                employee=data["employee"],
                amount=data["amount"],
                advance_date=data.get("advance_date"),
                payment_method=data["payment_method"],
                reference=data.get("reference", ""),
                notes=data.get("notes", ""),
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise _translate(exc)

        AuditLog.objects.create(
            organization_id=request.user.organization_id,
            actor=request.user,
            action_type=AuditLog.ACTION_CREATE,
            entity_table="employee_advances",
            entity_id=advance.id,
            before_value=None,
            after_value=json.loads(JSONRenderer().render(EmployeeAdvanceSerializer(advance).data)),
            ip_address=request.META.get("REMOTE_ADDR"),
        )
        return Response(EmployeeAdvanceSerializer(advance).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        advance = self.get_object()
        serializer = CancelLedgerEntrySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not hasattr(advance, "ledger_entry") or advance.ledger_entry is None:
            return Response(
                {"detail": "This advance has no linked ledger entry and cannot be cancelled here."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        before = json.loads(JSONRenderer().render(EmployeeAdvanceSerializer(advance).data))
        try:
            services.cancel_ledger_entry(
                entry=advance.ledger_entry, user=request.user, reason=serializer.validated_data.get("reason", "")
            )
        except DjangoValidationError as exc:
            raise _translate(exc)
        advance.refresh_from_db()
        AuditLog.objects.create(
            organization_id=request.user.organization_id,
            actor=request.user,
            action_type=AuditLog.ACTION_CANCEL,
            entity_table="employee_advances",
            entity_id=advance.id,
            before_value=before,
            after_value=json.loads(JSONRenderer().render(EmployeeAdvanceSerializer(advance).data)),
            ip_address=request.META.get("REMOTE_ADDR"),
        )
        return Response(EmployeeAdvanceSerializer(advance).data)


class EmployeeLedgerEntryViewSet(OrgScopedQuerysetMixin, viewsets.ReadOnlyModelViewSet):
    """
    The Employee Khata. Entries are posted/cancelled only through the
    actions below (routed through apps.employees.services) — never a
    plain ModelViewSet.create, so Employee.current_balance always stays
    correct and every posted row keeps an unbroken audit trail (module
    brief Sections 16/18).

    GET    /api/v1/employees/ledger-entries/                        list (Khata table)
    GET    /api/v1/employees/ledger-entries/{id}/                    retrieve
    POST   /api/v1/employees/ledger-entries/record_credit/            earning / bonus / overtime / other-earning
    POST   /api/v1/employees/ledger-entries/record_payment/           salary payment / fine / deduction / other-payment
    POST   /api/v1/employees/ledger-entries/{id}/cancel/               reverse a mis-recorded entry
    GET    /api/v1/employees/ledger-entries/dashboard/                 Salary/Khata dashboard stat cards
    GET    /api/v1/employees/ledger-entries/{id}/receipt/              printable payment receipt data

    Query params on list:
      ?employee=<uuid>
      ?entry_type=earning|bonus|overtime|other_earning|salary_payment|advance|fine|deduction|other_payment|adjustment
      ?direction=credit|debit
      ?payment_method=cash|bank_transfer|cheque|online|other
      ?date_after=/?date_before=
      ?search=                employee name / code / reference
      ?ordering=-transaction_date
    """

    queryset = EmployeeLedgerEntry.objects.select_related(
        "employee", "employee__department", "recorded_by", "advance"
    ).all()
    serializer_class = EmployeeLedgerEntrySerializer
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode]
    pagination_class = StandardResultsPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["employee__full_name", "employee__employee_code", "reference"]
    ordering_fields = ["transaction_date", "created_at", "amount"]
    ordering = ["-transaction_date", "-created_at"]

    permission_code_map = {
        "list": "employee.salary.view",
        "retrieve": "employee.salary.view",
        "record_credit": "employee.salary.create",
        "record_payment": "employee.salary.create",
        "cancel": "employee.salary.update",
        "dashboard": "employee.salary.view",
        "receipt": "employee.salary.receipt",
    }

    def get_permissions(self):
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

    def get_queryset(self):
        queryset = super().get_queryset()
        employee = self.request.query_params.get("employee")
        if employee:
            queryset = queryset.filter(employee_id=employee)
        entry_type = self.request.query_params.get("entry_type")
        valid_types = {choice for choice, _ in EmployeeLedgerEntry.ENTRY_TYPE_CHOICES}
        if entry_type in valid_types:
            queryset = queryset.filter(entry_type=entry_type)
        direction = self.request.query_params.get("direction")
        if direction in {EmployeeLedgerEntry.CREDIT, EmployeeLedgerEntry.DEBIT}:
            queryset = queryset.filter(direction=direction)
        payment_method = self.request.query_params.get("payment_method")
        if payment_method:
            queryset = queryset.filter(payment_method=payment_method)
        date_after = self.request.query_params.get("date_after")
        if date_after:
            queryset = queryset.filter(transaction_date__gte=date_after)
        date_before = self.request.query_params.get("date_before")
        if date_before:
            queryset = queryset.filter(transaction_date__lte=date_before)
        return queryset

    def _write_audit_log(self, request, action_type, instance, before_value=None):
        AuditLog.objects.create(
            organization_id=request.user.organization_id,
            actor=request.user,
            action_type=action_type,
            entity_table="employee_ledger_entries",
            entity_id=instance.id,
            before_value=before_value,
            after_value=json.loads(JSONRenderer().render(EmployeeLedgerEntrySerializer(instance).data)),
            ip_address=request.META.get("REMOTE_ADDR"),
        )

    @action(detail=False, methods=["post"])
    def record_credit(self, request):
        """Earning accrual / bonus / overtime / other earning (module
        brief Sections 5-7, 10)."""
        serializer = RecordCreditSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            entry = services.record_credit(
                employee=data["employee"],
                entry_type=data["entry_type"],
                amount=data["amount"],
                transaction_date=data.get("transaction_date"),
                period_label=data.get("period_label", ""),
                payment_method=data.get("payment_method", ""),
                reference=data.get("reference", ""),
                notes=data.get("notes", ""),
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise _translate(exc)
        self._write_audit_log(request, AuditLog.ACTION_CREATE, entry)
        return Response(EmployeeLedgerEntrySerializer(entry).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"])
    def record_payment(self, request):
        """The core "record a payment" action (module brief Section 4):
        salary/wage payout, fine, deduction, other payment — optionally
        settling outstanding advances in the same transaction."""
        serializer = RecordSalaryPaymentSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            entry, applied = services.record_salary_payment(
                employee=data["employee"],
                entry_type=data["entry_type"],
                amount=data["amount"],
                payment_method=data["payment_method"],
                transaction_date=data.get("transaction_date"),
                period_label=data.get("period_label", ""),
                reference=data.get("reference", ""),
                notes=data.get("notes", ""),
                gross_amount=data.get("gross_amount", 0),
                advance_settlement_amount=data.get("advance_settlement_amount", 0),
                user=request.user,
            )
        except DjangoValidationError as exc:
            raise _translate(exc)
        self._write_audit_log(request, AuditLog.ACTION_CREATE, entry)
        response_data = EmployeeLedgerEntrySerializer(entry).data
        response_data["advances_settled"] = [
            {"advance": str(advance.id), "applied_amount": applied_amount} for advance, applied_amount in applied
        ]
        return Response(response_data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        entry = self.get_object()
        serializer = CancelLedgerEntrySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        before = json.loads(JSONRenderer().render(EmployeeLedgerEntrySerializer(entry).data))
        try:
            services.cancel_ledger_entry(
                entry=entry, user=request.user, reason=serializer.validated_data.get("reason", "")
            )
        except DjangoValidationError as exc:
            raise _translate(exc)
        entry.refresh_from_db()
        self._write_audit_log(request, AuditLog.ACTION_CANCEL, entry, before_value=before)
        return Response(EmployeeLedgerEntrySerializer(entry).data)

    @action(detail=True, methods=["get"])
    def receipt(self, request, pk=None):
        """
        Printable payment receipt data (module brief Section 14) — JSON
        the frontend renders/prints, not a generated file, same pattern
        as apps.sales' invoice-data action. Only meaningful for DEBIT
        entries (a payment/advance actually handed to the employee).
        """
        entry = self.get_object()
        employee = entry.employee
        organization = employee.organization
        data = {
            "company": {
                "name": organization.name,
                "address": getattr(organization, "address", ""),
            },
            "employee": {
                "id": str(employee.id),
                "employee_code": employee.employee_code,
                "full_name": employee.full_name,
                "payment_frequency": employee.payment_frequency,
                "payment_frequency_display": employee.get_payment_frequency_display(),
            },
            "payment": {
                "id": str(entry.id),
                "entry_type": entry.entry_type,
                "entry_type_display": entry.get_entry_type_display(),
                "period_label": entry.period_label,
                "gross_amount": entry.gross_amount,
                "advance_deduction": entry.advance_settlement_amount,
                "net_paid": entry.amount,
                "payment_method": entry.payment_method,
                "payment_method_display": entry.get_payment_method_display(),
                "payment_date": entry.transaction_date,
                "reference": entry.reference,
                "recorded_by": getattr(entry.recorded_by, "full_name", None),
                "is_cancelled": entry.is_cancelled,
            },
        }
        return Response(data)

    @action(detail=False, methods=["get"])
    def dashboard(self, request):
        """
        Employee Salary / Khata dashboard stat cards (module brief
        Section 11) — real aggregates only, same discipline as
        apps.sales.views.SalesOrderViewSet.dashboard. Cancelled entries
        are excluded from every money total below.
        """
        org = request.user.organization
        today = timezone.localdate()
        month_start = today.replace(day=1)

        live_entries = EmployeeLedgerEntry.objects.filter(organization=org, is_cancelled=False)
        payment_entries = live_entries.filter(direction=EmployeeLedgerEntry.DEBIT)

        today_totals = payment_entries.filter(transaction_date=today).aggregate(
            total=Sum("amount"), count=Count("id")
        )
        month_totals = payment_entries.filter(transaction_date__gte=month_start).aggregate(
            total=Sum("amount"), count=Count("id")
        )
        all_time_totals = payment_entries.aggregate(total=Sum("amount"), count=Count("id"))

        active_employees = Employee.objects.filter(organization=org, is_deleted=False)
        frequency_counts = dict(
            active_employees.values_list("payment_frequency").annotate(count=Count("id")).order_by()
        )

        outstanding_advances_qs = EmployeeAdvance.objects.filter(
            organization=org, status__in=[EmployeeAdvance.OUTSTANDING, EmployeeAdvance.PARTIALLY_SETTLED]
        )
        outstanding_advances_total = outstanding_advances_qs.aggregate(total=Sum("remaining_amount"))["total"] or 0
        employees_with_advance = active_employees.filter(outstanding_advance_total__gt=0).count()

        employees_paid_today = (
            payment_entries.filter(transaction_date=today).values("employee_id").distinct().count()
        )

        return Response(
            {
                "today_payments_total": today_totals["total"] or 0,
                "today_payments_count": today_totals["count"] or 0,
                "month_payments_total": month_totals["total"] or 0,
                "month_payments_count": month_totals["count"] or 0,
                "total_payments_all_time": all_time_totals["total"] or 0,
                "total_payments_count": all_time_totals["count"] or 0,
                "outstanding_advances_total": outstanding_advances_total,
                "employees_with_outstanding_advance": employees_with_advance,
                "daily_employees": frequency_counts.get(Employee.DAILY, 0),
                "weekly_employees": frequency_counts.get(Employee.WEEKLY, 0),
                "monthly_employees": frequency_counts.get(Employee.MONTHLY, 0),
                "custom_employees": frequency_counts.get(Employee.CUSTOM, 0),
                "employees_paid_today": employees_paid_today,
                "total_active_employees": active_employees.count(),
            }
        )
