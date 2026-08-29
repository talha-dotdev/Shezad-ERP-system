from decimal import Decimal

from django.utils.translation import gettext_lazy as _
from rest_framework import serializers

from .models import (
    PAYMENT_METHOD_CHOICES,
    KhataAdjustment,
    KhataPayment,
    Loan,
    LoanDocument,
    LoanRepayment,
    PartyType,
)


def _org_queryset(model, request):
    org = getattr(request.user, "organization", None)
    if org is None:
        return model.objects.none()
    return model.objects.filter(organization=org)


# ---------------------------------------------------------------------------
# Loans
# ---------------------------------------------------------------------------

class LoanRepaymentSerializer(serializers.ModelSerializer):
    recorded_by_name = serializers.CharField(source="recorded_by.full_name", read_only=True)

    class Meta:
        model = LoanRepayment
        fields = [
            "id", "loan", "amount", "payment_method", "payment_date", "reference", "notes",
            "recorded_by", "recorded_by_name", "is_cancelled", "cancelled_by", "cancelled_at",
            "cancel_reason", "created_at",
        ]
        read_only_fields = [
            "id", "loan", "recorded_by", "recorded_by_name", "is_cancelled", "cancelled_by",
            "cancelled_at", "cancel_reason", "created_at",
        ]


class LoanRepaymentInputSerializer(serializers.Serializer):
    """Input-only shape for the repay action — kept separate from the
    model serializer, mirroring PurchasePaymentInputSerializer, since
    the service function (not this serializer) does the actual create."""
    amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=Decimal("0.01"))
    payment_method = serializers.ChoiceField(choices=[c[0] for c in LoanRepayment._meta.get_field("payment_method").choices])
    payment_date = serializers.DateField(required=False)
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class LoanDocumentSerializer(serializers.ModelSerializer):
    uploaded_by_name = serializers.CharField(source="uploaded_by.full_name", read_only=True)

    class Meta:
        model = LoanDocument
        fields = ["id", "loan", "document_type", "file", "notes", "uploaded_by", "uploaded_by_name", "created_at"]
        read_only_fields = ["id", "loan", "uploaded_by", "uploaded_by_name", "created_at"]


class LoanListSerializer(serializers.ModelSerializer):
    total_repaid = serializers.DecimalField(max_digits=15, decimal_places=2, read_only=True)
    outstanding_amount = serializers.DecimalField(max_digits=15, decimal_places=2, read_only=True)

    class Meta:
        model = Loan
        fields = [
            "id", "loan_number", "direction", "counterparty_name", "counterparty_type",
            "principal_amount", "loan_date", "due_date", "status",
            "total_repaid", "outstanding_amount",
        ]


class LoanDetailSerializer(serializers.ModelSerializer):
    total_interest_amount = serializers.DecimalField(max_digits=15, decimal_places=2, read_only=True)
    total_repayable = serializers.DecimalField(max_digits=15, decimal_places=2, read_only=True)
    total_repaid = serializers.DecimalField(max_digits=15, decimal_places=2, read_only=True)
    outstanding_amount = serializers.DecimalField(max_digits=15, decimal_places=2, read_only=True)
    repayments = LoanRepaymentSerializer(many=True, read_only=True)
    documents = LoanDocumentSerializer(many=True, read_only=True)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True)

    class Meta:
        model = Loan
        fields = [
            "id", "loan_number", "direction", "counterparty_name", "counterparty_type",
            "counterparty_phone", "counterparty_address", "principal_amount", "loan_date",
            "due_date", "interest_type", "interest_value", "total_interest_amount",
            "total_repayable", "total_repaid", "outstanding_amount", "purpose", "reference",
            "notes", "status", "cancelled_by", "cancelled_at", "cancel_reason",
            "created_by", "created_by_name", "created_at", "updated_at",
            "repayments", "documents",
        ]
        read_only_fields = [
            "id", "loan_number", "status", "cancelled_by", "cancelled_at", "cancel_reason",
            "created_by", "created_by_name", "created_at", "updated_at", "repayments", "documents",
        ]


class LoanCreateSerializer(serializers.Serializer):
    """
    Input-only — apps/khata/services.py::disburse_loan does the actual
    create, same "serializer validates, service creates" split as
    apps.purchases.PurchaseReturnCreateSerializer.
    """
    direction = serializers.ChoiceField(choices=[c[0] for c in Loan.DIRECTION_CHOICES])
    counterparty_name = serializers.CharField(max_length=255)
    counterparty_type = serializers.ChoiceField(choices=[c[0] for c in Loan.COUNTERPARTY_TYPE_CHOICES], default=Loan.INDIVIDUAL)
    counterparty_phone = serializers.CharField(required=False, allow_blank=True, default="")
    counterparty_address = serializers.CharField(required=False, allow_blank=True, default="")
    principal_amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=Decimal("0.01"))
    loan_date = serializers.DateField(required=False)
    due_date = serializers.DateField(required=False, allow_null=True)
    interest_type = serializers.ChoiceField(choices=[c[0] for c in Loan.INTEREST_TYPE_CHOICES], default=Loan.NONE)
    interest_value = serializers.DecimalField(max_digits=15, decimal_places=2, required=False, default=Decimal("0.00"))
    purpose = serializers.CharField(required=False, allow_blank=True, default="")
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")


# ---------------------------------------------------------------------------
# Khata Payments ("other" standalone receivables/payables only)
# ---------------------------------------------------------------------------

class KhataPaymentSerializer(serializers.ModelSerializer):
    recorded_by_name = serializers.CharField(source="recorded_by.full_name", read_only=True)

    class Meta:
        model = KhataPayment
        fields = [
            "id", "payment_number", "direction", "payment_type",
            "account_name", "amount", "payment_method", "payment_date", "reference", "notes",
            "recorded_by", "recorded_by_name", "is_cancelled",
            "cancelled_by", "cancelled_at", "cancel_reason", "created_at",
        ]
        read_only_fields = [
            "id", "payment_number", "recorded_by", "recorded_by_name", "is_cancelled",
            "cancelled_by", "cancelled_at", "cancel_reason", "created_at",
        ]


class KhataPaymentCreateSerializer(serializers.Serializer):
    direction = serializers.ChoiceField(choices=[c[0] for c in KhataPayment.DIRECTION_CHOICES])
    payment_type = serializers.ChoiceField(choices=[c[0] for c in KhataPayment.PAYMENT_TYPE_CHOICES])
    account_name = serializers.CharField()
    amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=Decimal("0.01"))
    payment_method = serializers.ChoiceField(choices=[c[0] for c in PAYMENT_METHOD_CHOICES])
    payment_date = serializers.DateField(required=False)
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")


# ---------------------------------------------------------------------------
# Adjustments
# ---------------------------------------------------------------------------

class KhataAdjustmentSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True)

    class Meta:
        model = KhataAdjustment
        fields = [
            "id", "adjustment_number", "party_type", "party_id", "party_display_name",
            "adjustment_type", "amount", "adjustment_date", "reason", "reference", "notes",
            "created_by", "created_by_name", "is_reversed", "reversed_by", "reversed_at",
            "reversal_reason", "reverses", "created_at",
        ]
        read_only_fields = [
            "id", "adjustment_number", "party_display_name", "created_by", "created_by_name",
            "is_reversed", "reversed_by", "reversed_at", "reversal_reason", "reverses", "created_at",
        ]


class KhataAdjustmentCreateSerializer(serializers.Serializer):
    party_type = serializers.ChoiceField(choices=[c[0] for c in PartyType.choices])
    party_id = serializers.UUIDField()
    adjustment_type = serializers.ChoiceField(choices=[c[0] for c in KhataAdjustment.ADJUSTMENT_TYPE_CHOICES])
    amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=Decimal("0.01"))
    adjustment_date = serializers.DateField(required=False)
    reason = serializers.CharField()
    reference = serializers.CharField(required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")


class KhataAdjustmentReverseSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True, default="")


# ---------------------------------------------------------------------------
# Statements / dashboard — plain read-only shapes, not ModelSerializers,
# since these are computed dicts from services.py, not a single model
# instance.
# ---------------------------------------------------------------------------

class StatementRowSerializer(serializers.Serializer):
    date = serializers.DateField()
    type = serializers.CharField()
    reference = serializers.CharField(allow_blank=True)
    description = serializers.CharField(allow_blank=True)
    debit = serializers.DecimalField(max_digits=15, decimal_places=2)
    credit = serializers.DecimalField(max_digits=15, decimal_places=2)
    balance = serializers.DecimalField(max_digits=15, decimal_places=2)
    source = serializers.CharField()
    source_id = serializers.UUIDField()
