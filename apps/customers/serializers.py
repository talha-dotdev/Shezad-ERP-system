from decimal import Decimal

from rest_framework import serializers

from .models import Customer


class CreatedBySerializer(serializers.Serializer):
    """Minimal read-only embed — avoids pulling in the full accounts
    UserSerializer (which also queries roles) just to show who added a
    customer."""

    id = serializers.UUIDField()
    full_name = serializers.CharField()


def _signed_opening_balance(instance):
    """
    opening_balance is stored as a plain non-negative amount; its sign
    depends on opening_balance_type:
      - receivable: the customer owes this amount  -> positive
      - advance:    the customer has pre-paid this  -> negative (it
        reduces what they owe)
    """
    if instance.opening_balance_type == Customer.ADVANCE:
        return -instance.opening_balance
    return instance.opening_balance


def _current_balance(instance):
    """
    Current Balance = Opening Balance (signed) + Sales/Debits - Payments/
    Credits. Now that the Sales module exists, this folds in every
    non-cancelled SalesOrder's amount_due (grand_total already net of
    that sale's own non-cancelled payments — see
    apps.sales.services.recalculate_payment_state) — no separate Khata
    ledger needed for this figure yet, per this function's own prior
    docstring inviting exactly this change.

    Lazy import: apps.customers doesn't otherwise depend on apps.sales;
    only this one function does, and only once Sales rows actually
    exist for the customer.
    """
    from django.apps import apps as django_apps

    balance = _signed_opening_balance(instance)
    if django_apps.is_installed("apps.sales"):
        from django.db.models import Sum

        from apps.sales.models import SalesOrder

        # DRAFT sales aren't a real commitment yet (still editable,
        # not yet stock-committed), so they're excluded here the same
        # way CANCELLED is — otherwise apps.sales.services.confirm_sale's
        # own credit-limit check (current_balance + this sale's total)
        # would double-count the very sale being confirmed.
        outstanding = (
            SalesOrder.objects.filter(customer=instance)
            .exclude(status__in=[SalesOrder.DRAFT, SalesOrder.CANCELLED])
            .aggregate(total=Sum("amount_due"))["total"]
        )
        balance += outstanding or Decimal("0")
    return balance


class CustomerListSerializer(serializers.ModelSerializer):
    """Lighter shape for the list/table view — leaves out address/notes/
    contact-detail fields the table doesn't render, so a 20-row page
    doesn't ship data the UI throws away."""

    current_balance = serializers.SerializerMethodField()

    class Meta:
        model = Customer
        fields = [
            "id",
            "customer_code",
            "name",
            "company_name",
            "customer_type",
            "phone",
            "city",
            "category",
            "current_balance",
            "credit_limit",
            "is_active",
            "is_deleted",
            "created_at",
        ]
        read_only_fields = fields

    def get_current_balance(self, instance):
        return str(_current_balance(instance))


class CustomerSerializer(serializers.ModelSerializer):
    """
    Full read/write shape — used for retrieve (profile page) and for
    create/update. `organization`, `created_by`, and `customer_code` are
    all set by the model/view, never taken from client input:
    `customer_code` is generated in Customer.save() (see models.py), and
    `organization`/`created_by` come from the authenticated request in
    the view — a user can't create a customer under another organization,
    forge who added it, or pick their own code.
    """

    created_by = CreatedBySerializer(read_only=True)
    current_balance = serializers.SerializerMethodField()
    available_credit = serializers.SerializerMethodField()

    class Meta:
        model = Customer
        fields = [
            "id",
            "organization",
            "customer_code",
            "name",
            "customer_type",
            "company_name",
            "phone",
            "alternate_phone",
            "whatsapp",
            "email",
            "cnic",
            "ntn",
            "city",
            "province",
            "postal_code",
            "address",
            "category",
            "payment_terms",
            "credit_limit",
            "is_active",
            "opening_balance",
            "opening_balance_type",
            "current_balance",
            "available_credit",
            "notes",
            "is_deleted",
            "deleted_at",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "organization",
            "customer_code",
            "is_deleted",
            "deleted_at",
            "created_by",
            "current_balance",
            "available_credit",
            "created_at",
            "updated_at",
        ]

    def get_current_balance(self, instance):
        return str(_current_balance(instance))

    def get_available_credit(self, instance):
        """
        credit_limit - current receivable balance. Only meaningful when
        the customer currently owes money (a positive current_balance);
        if they're in advance/credit themselves, available credit is
        simply their full credit_limit. Not clamped to zero — a negative
        value here is meaningful (they're over their limit) and hiding
        that would be actively unhelpful to whoever's looking at it.
        """
        balance = _current_balance(instance)
        owed = balance if balance > 0 else Decimal("0")
        return str(instance.credit_limit - owed)

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Name cannot be blank.")
        return value

    def validate_phone(self, value):
        request = self.context.get("request")
        org_id = getattr(getattr(request, "user", None), "organization_id", None)
        queryset = Customer.objects.filter(
            organization_id=org_id, phone=value, is_deleted=False
        )
        if self.instance is not None:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError(
                "A customer with this phone number already exists."
            )
        return value

    # NOTE: there is deliberately no cross-field check comparing
    # opening_balance against credit_limit. They represent unrelated
    # things — opening_balance is the customer's real starting balance
    # when the business began using this ERP, credit_limit is a policy
    # cap on future credit — and a customer can (correctly) already owe
    # more than their newly-assigned limit. Each field still has its own
    # non-negative validator (see Customer model's MinValueValidator(0)),
    # applied automatically here since this is a ModelSerializer.
