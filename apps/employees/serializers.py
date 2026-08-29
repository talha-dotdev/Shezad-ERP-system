from datetime import date

from rest_framework import serializers

from .models import (
    PAYMENT_METHOD_CHOICES,
    Attendance,
    Department,
    Designation,
    Employee,
    EmployeeAdvance,
    EmployeeDocument,
    EmployeeLedgerEntry,
)


class CreatedBySerializer(serializers.Serializer):
    """Minimal read-only embed, same shape/rationale as
    apps.customers.serializers.CreatedBySerializer — avoids pulling in the
    full accounts UserSerializer just to show who added a record."""

    id = serializers.UUIDField()
    full_name = serializers.CharField()


class DepartmentSerializer(serializers.ModelSerializer):
    employee_count = serializers.SerializerMethodField()

    class Meta:
        model = Department
        fields = ["id", "name", "description", "is_active", "employee_count", "created_at", "updated_at"]
        read_only_fields = ["id", "employee_count", "created_at", "updated_at"]

    def get_employee_count(self, instance):
        return instance.employees.filter(is_deleted=False).count()

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Name cannot be blank.")
        request = self.context.get("request")
        org_id = getattr(getattr(request, "user", None), "organization_id", None)
        queryset = Department.objects.filter(organization_id=org_id, name__iexact=value)
        if self.instance is not None:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("A department with this name already exists.")
        return value


class DesignationSerializer(serializers.ModelSerializer):
    employee_count = serializers.SerializerMethodField()

    class Meta:
        model = Designation
        fields = ["id", "name", "description", "is_active", "employee_count", "created_at", "updated_at"]
        read_only_fields = ["id", "employee_count", "created_at", "updated_at"]

    def get_employee_count(self, instance):
        return instance.employees.filter(is_deleted=False).count()

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Name cannot be blank.")
        request = self.context.get("request")
        org_id = getattr(getattr(request, "user", None), "organization_id", None)
        queryset = Designation.objects.filter(organization_id=org_id, name__iexact=value)
        if self.instance is not None:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("A designation with this name already exists.")
        return value


class EmployeeDocumentSerializer(serializers.ModelSerializer):
    uploaded_by = CreatedBySerializer(read_only=True)
    document_type_display = serializers.CharField(source="get_document_type_display", read_only=True)

    class Meta:
        model = EmployeeDocument
        fields = [
            "id",
            "employee",
            "document_type",
            "document_type_display",
            "file",
            "notes",
            "uploaded_by",
            "created_at",
        ]
        read_only_fields = ["id", "uploaded_by", "created_at"]


class EmployeeListSerializer(serializers.ModelSerializer):
    """Lighter shape for the list/table view, same rationale as
    apps.customers.serializers.CustomerListSerializer."""

    department_name = serializers.CharField(source="department.name", read_only=True, default=None)
    designation_name = serializers.CharField(source="designation.name", read_only=True, default=None)
    payment_frequency_display = serializers.CharField(source="get_payment_frequency_display", read_only=True)
    rate = serializers.SerializerMethodField()

    class Meta:
        model = Employee
        fields = [
            "id",
            "employee_code",
            "full_name",
            "photo",
            "department",
            "department_name",
            "designation",
            "designation_name",
            "mobile",
            "employment_type",
            "status",
            "joining_date",
            "is_deleted",
            "created_at",
            # Salary / Khata — list-page columns (module brief Section 12)
            "payment_frequency",
            "payment_frequency_display",
            "rate",
            "current_balance",
            "outstanding_advance_total",
            "last_payment_date",
        ]
        read_only_fields = fields

    def get_rate(self, instance):
        """The single rate that matches this employee's payment_frequency
        — saves the frontend list table from picking the right one of
        four fields itself."""
        return {
            Employee.DAILY: instance.daily_rate,
            Employee.WEEKLY: instance.weekly_rate,
            Employee.MONTHLY: instance.monthly_salary,
            Employee.CUSTOM: instance.custom_payment_amount,
        }.get(instance.payment_frequency)


class EmployeeSerializer(serializers.ModelSerializer):
    """Full read/write shape for create/update/retrieve — same pattern as
    apps.customers.serializers.CustomerSerializer: `organization`,
    `created_by`, and `employee_code` are all set by the model/view, never
    taken from client input."""

    created_by = CreatedBySerializer(read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True, default=None)
    designation_name = serializers.CharField(source="designation.name", read_only=True, default=None)
    supervisor_name = serializers.CharField(source="supervisor.full_name", read_only=True, default=None)
    attendance_summary = serializers.SerializerMethodField()

    class Meta:
        model = Employee
        fields = [
            "id",
            "organization",
            "employee_code",
            "full_name",
            "photo",
            "cnic",
            "mobile",
            "whatsapp",
            "email",
            "address",
            "city",
            "joining_date",
            "department",
            "department_name",
            "designation",
            "designation_name",
            "employment_type",
            "status",
            "supervisor",
            "supervisor_name",
            "notes",
            "attendance_summary",
            # Salary / Khata
            "payment_frequency",
            "daily_rate",
            "weekly_rate",
            "monthly_salary",
            "custom_payment_amount",
            "custom_payment_notes",
            "current_balance",
            "outstanding_advance_total",
            "last_payment_date",
            "is_deleted",
            "deleted_at",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "organization",
            "employee_code",
            "current_balance",
            "outstanding_advance_total",
            "last_payment_date",
            "is_deleted",
            "deleted_at",
            "created_by",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        """The rate field matching the (possibly-updated) payment_frequency
        should be present — a Daily employee needs a daily_rate, etc.
        Custom is exempt (custom_payment_notes alone may fully describe
        the arrangement, per the module brief's "custom agreed
        amount/frequency/arrangement" wording)."""
        frequency = attrs.get("payment_frequency", getattr(self.instance, "payment_frequency", None))
        rate_field = {
            Employee.DAILY: "daily_rate",
            Employee.WEEKLY: "weekly_rate",
            Employee.MONTHLY: "monthly_salary",
        }.get(frequency)
        if rate_field:
            value = attrs.get(rate_field, getattr(self.instance, rate_field, None))
            if value is None:
                raise serializers.ValidationError(
                    {rate_field: f"Required when payment frequency is {frequency}."}
                )
        return attrs

    def get_attendance_summary(self, instance):
        """Current-calendar-month counts by status — enough for the
        Employee Detail page's "Present: 22 / Late: 3 / ..." tile without
        a separate endpoint. Deliberately month-to-date only; the fuller
        date-range breakdown lives in AttendanceHistoryView."""
        today = date.today()
        records = instance.attendance_records.filter(date__year=today.year, date__month=today.month)
        counts = {choice: 0 for choice, _ in Attendance.STATUS_CHOICES}
        for row in records.values_list("status", flat=True):
            counts[row] = counts.get(row, 0) + 1
        return counts

    def _validate_org_scoped_fk(self, value, field_label):
        if value is None:
            return value
        request = self.context.get("request")
        org_id = getattr(getattr(request, "user", None), "organization_id", None)
        if value.organization_id != org_id:
            raise serializers.ValidationError(f"That {field_label} does not belong to your organization.")
        return value

    def validate_department(self, value):
        return self._validate_org_scoped_fk(value, "department")

    def validate_designation(self, value):
        return self._validate_org_scoped_fk(value, "designation")

    def validate_supervisor(self, value):
        value = self._validate_org_scoped_fk(value, "supervisor")
        if value is not None and self.instance is not None and value.pk == self.instance.pk:
            raise serializers.ValidationError("An employee cannot be their own supervisor.")
        return value

    def validate_full_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Full name cannot be blank.")
        return value

    def validate_mobile(self, value):
        request = self.context.get("request")
        org_id = getattr(getattr(request, "user", None), "organization_id", None)
        queryset = Employee.objects.filter(organization_id=org_id, mobile=value, is_deleted=False)
        if self.instance is not None:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError("An employee with this mobile number already exists.")
        return value


class AttendanceSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)
    department_name = serializers.CharField(source="employee.department.name", read_only=True, default=None)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    working_hours = serializers.SerializerMethodField()
    created_by = CreatedBySerializer(read_only=True)

    class Meta:
        model = Attendance
        fields = [
            "id",
            "employee",
            "employee_name",
            "employee_code",
            "department_name",
            "date",
            "check_in",
            "check_out",
            "status",
            "status_display",
            "working_hours",
            "notes",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_by", "created_at", "updated_at"]

    def get_working_hours(self, instance):
        hours = instance.working_hours
        return str(hours) if hours is not None else None

    def validate_employee(self, value):
        request = self.context.get("request")
        org_id = getattr(getattr(request, "user", None), "organization_id", None)
        if value.organization_id != org_id:
            raise serializers.ValidationError("That employee does not belong to your organization.")
        if value.is_deleted:
            raise serializers.ValidationError("Cannot mark attendance for an archived employee.")
        return value

    def validate(self, attrs):
        check_in = attrs.get("check_in", getattr(self.instance, "check_in", None))
        check_out = attrs.get("check_out", getattr(self.instance, "check_out", None))
        if check_in and check_out and check_out <= check_in:
            raise serializers.ValidationError({"check_out": "Check-out must be after check-in."})

        employee = attrs.get("employee", getattr(self.instance, "employee", None))
        attendance_date = attrs.get("date", getattr(self.instance, "date", None))
        if employee is not None and attendance_date is not None:
            request = self.context.get("request")
            org_id = getattr(getattr(request, "user", None), "organization_id", None)
            queryset = Attendance.objects.filter(
                organization_id=org_id, employee=employee, date=attendance_date
            )
            if self.instance is not None:
                queryset = queryset.exclude(pk=self.instance.pk)
            if queryset.exists():
                raise serializers.ValidationError(
                    "An attendance record already exists for this employee on this date."
                )
        return attrs


# ---------------------------------------------------------------------------
# Salary / Employee Khata
# ---------------------------------------------------------------------------

class EmployeeAdvanceSerializer(serializers.ModelSerializer):
    """Read shape for an advance record — settlement fields
    (remaining_amount/status) are maintained only by
    apps.employees.services, never client-writable."""

    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    payment_method_display = serializers.CharField(source="get_payment_method_display", read_only=True)
    recorded_by = CreatedBySerializer(read_only=True)
    settled_amount = serializers.SerializerMethodField()

    class Meta:
        model = EmployeeAdvance
        fields = [
            "id",
            "employee",
            "employee_name",
            "employee_code",
            "amount",
            "remaining_amount",
            "settled_amount",
            "status",
            "status_display",
            "advance_date",
            "payment_method",
            "payment_method_display",
            "reference",
            "notes",
            "recorded_by",
            "cancelled_by",
            "cancelled_at",
            "cancel_reason",
            "created_at",
        ]
        read_only_fields = fields

    def get_settled_amount(self, instance):
        return instance.amount - instance.remaining_amount


class RecordAdvanceSerializer(serializers.Serializer):
    """Input shape for POST .../advances/ — routed through
    apps.employees.services.record_advance, never a plain
    ModelSerializer.create(), so Employee.current_balance /
    outstanding_advance_total always stay in sync."""

    employee = serializers.PrimaryKeyRelatedField(queryset=Employee.objects.all())
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0.01)
    advance_date = serializers.DateField(required=False)
    payment_method = serializers.ChoiceField(choices=PAYMENT_METHOD_CHOICES)
    reference = serializers.CharField(required=False, allow_blank=True, max_length=100)
    notes = serializers.CharField(required=False, allow_blank=True)

    def validate_employee(self, value):
        request = self.context.get("request")
        org_id = getattr(getattr(request, "user", None), "organization_id", None)
        if value.organization_id != org_id:
            raise serializers.ValidationError("That employee does not belong to your organization.")
        if value.is_deleted:
            raise serializers.ValidationError("Cannot record an advance for an archived employee.")
        return value


class EmployeeLedgerEntrySerializer(serializers.ModelSerializer):
    """Read shape for one Khata line item — the ledger/Khata table
    (module brief Section 3/13)."""

    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_code = serializers.CharField(source="employee.employee_code", read_only=True)
    entry_type_display = serializers.CharField(source="get_entry_type_display", read_only=True)
    direction_display = serializers.CharField(source="get_direction_display", read_only=True)
    payment_method_display = serializers.CharField(source="get_payment_method_display", read_only=True)
    recorded_by = CreatedBySerializer(read_only=True)
    debit = serializers.SerializerMethodField()
    credit = serializers.SerializerMethodField()

    class Meta:
        model = EmployeeLedgerEntry
        fields = [
            "id",
            "employee",
            "employee_name",
            "employee_code",
            "entry_type",
            "entry_type_display",
            "direction",
            "direction_display",
            "amount",
            "gross_amount",
            "debit",
            "credit",
            "balance_after",
            "payment_method",
            "payment_method_display",
            "reference",
            "notes",
            "transaction_date",
            "period_label",
            "advance",
            "advance_settlement_amount",
            "recorded_by",
            "is_cancelled",
            "cancelled_by",
            "cancelled_at",
            "cancel_reason",
            "created_at",
        ]
        read_only_fields = fields

    def get_debit(self, instance):
        return instance.amount if instance.direction == EmployeeLedgerEntry.DEBIT else None

    def get_credit(self, instance):
        return instance.amount if instance.direction == EmployeeLedgerEntry.CREDIT else None


class RecordCreditSerializer(serializers.Serializer):
    """Input shape for posting an earning/bonus/overtime/other-earning
    credit — routed through apps.employees.services.record_credit."""

    employee = serializers.PrimaryKeyRelatedField(queryset=Employee.objects.all())
    entry_type = serializers.ChoiceField(
        choices=[c for c in EmployeeLedgerEntry.ENTRY_TYPE_CHOICES if c[0] in EmployeeLedgerEntry.CREDIT_TYPES or c[0] == EmployeeLedgerEntry.ADJUSTMENT]
    )
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0.01)
    transaction_date = serializers.DateField(required=False)
    period_label = serializers.CharField(required=False, allow_blank=True, max_length=100)
    payment_method = serializers.ChoiceField(required=False, allow_blank=True, choices=PAYMENT_METHOD_CHOICES)
    reference = serializers.CharField(required=False, allow_blank=True, max_length=100)
    notes = serializers.CharField(required=False, allow_blank=True)

    def validate_employee(self, value):
        request = self.context.get("request")
        org_id = getattr(getattr(request, "user", None), "organization_id", None)
        if value.organization_id != org_id:
            raise serializers.ValidationError("That employee does not belong to your organization.")
        return value


class RecordSalaryPaymentSerializer(serializers.Serializer):
    """Input shape for POST .../ledger-entries/record_payment/ — the
    core "record a payment" action (module brief Section 4). `amount`
    is the net cash actually handed over; the frontend computes it from
    gross + bonus + overtime - advance_settlement_amount - fine -
    deduction and shows that breakdown on the receipt, but only the net
    figure and the advance-settlement figure are posted here (see
    apps.employees.services.record_salary_payment)."""

    employee = serializers.PrimaryKeyRelatedField(queryset=Employee.objects.all())
    entry_type = serializers.ChoiceField(
        choices=[c for c in EmployeeLedgerEntry.ENTRY_TYPE_CHOICES if c[0] in EmployeeLedgerEntry.DEBIT_TYPES or c[0] == EmployeeLedgerEntry.ADJUSTMENT]
    )
    amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0.01)
    gross_amount = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0, required=False, default=0)
    payment_method = serializers.ChoiceField(choices=PAYMENT_METHOD_CHOICES)
    transaction_date = serializers.DateField(required=False)
    period_label = serializers.CharField(required=False, allow_blank=True, max_length=100)
    reference = serializers.CharField(required=False, allow_blank=True, max_length=100)
    notes = serializers.CharField(required=False, allow_blank=True)
    advance_settlement_amount = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=0, required=False, default=0
    )

    def validate_employee(self, value):
        request = self.context.get("request")
        org_id = getattr(getattr(request, "user", None), "organization_id", None)
        if value.organization_id != org_id:
            raise serializers.ValidationError("That employee does not belong to your organization.")
        if value.is_deleted:
            raise serializers.ValidationError("Cannot record a payment for an archived employee.")
        return value


class CancelLedgerEntrySerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True)
