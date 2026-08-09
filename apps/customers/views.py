import json

from django.conf import settings
from django.utils import timezone
from rest_framework import filters, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response

from apps.accounts.permissions import RequiresStepUp
from apps.core.models import AuditLog
from apps.core.pagination import StandardResultsPagination
from apps.core.permissions import HasPermissionCode, IsSameOrganization
from apps.core.views import OrgScopedQuerysetMixin

from .models import Customer
from .serializers import CustomerListSerializer, CustomerSerializer


def _snapshot(instance):
    """
    Plain-JSON-safe representation of a Customer for AuditLog's JSONField.

    serializer.data on its own still holds Python objects for some fields
    (UUID for `id`/`organization`, Decimal for the money fields) — fine for
    DRF's own response rendering, but psycopg2/sqlite3's JSON adapters
    can't serialize a bare UUID or Decimal. Routing it through DRF's own
    JSONRenderer (the same one used to build API responses) and back
    guarantees the exact same coercion rules the API already uses, instead
    of hand-rolling a second, possibly-inconsistent encoder here.
    """
    return json.loads(JSONRenderer().render(CustomerSerializer(instance).data))


def _write_audit_log(request, action_type, instance, before_value=None):
    """
    Records a Customer create/update/archive/restore in the existing,
    shared AuditLog table (apps.core.models.AuditLog) — not a new logging
    mechanism, just this module writing into the one that already exists,
    the same way any future module should.
    """
    AuditLog.objects.create(
        organization_id=request.user.organization_id,
        actor=request.user,
        action_type=action_type,
        entity_table="customers",
        entity_id=instance.id,
        before_value=before_value,
        after_value=_snapshot(instance),
        ip_address=request.META.get("REMOTE_ADDR"),
    )


class CustomerViewSet(OrgScopedQuerysetMixin, viewsets.ModelViewSet):
    """
    Phase 2 — Customers module.

    GET    /api/customers/customers/            list (search, filter, sort, paginate)
    POST   /api/customers/customers/             create
    GET    /api/customers/customers/{id}/        retrieve (profile page)
    PUT    /api/customers/customers/{id}/        update
    PATCH  /api/customers/customers/{id}/        partial update
    DELETE /api/customers/customers/{id}/        archive (soft delete, not a real DELETE)
    POST   /api/customers/customers/{id}/restore/  un-archive

    Query params on list:
      ?search=              matches name / phone / email / city
      ?ordering=name,-created_at   any field in `ordering_fields`
      ?customer_type=individual|business
      ?is_active=true|false
      ?status=active|archived|all  (default: active — excludes archived rows)
      ?page= / ?page_size=

    Permissions: IsAuthenticated + IsSameOrganization (object-level tenant
    isolation, from apps.core.permissions) + HasPermissionCode, using the
    existing Role -> Permission system (apps.accounts). Required codes per
    action are declared in `permission_code_map` below and seeded into the
    Permission catalog by migration 0002_seed_permissions — an Owner/Admin
    grants them to Roles through the existing Role/RolePermission screens,
    no new permission mechanism.

    Phase 5 adds RequiresStepUp("customers") on top of the above — SRS
    Phase 5 names Customers explicitly as a module that must ask the
    person to re-verify their identity (password or OTP) before the page
    opens, even mid-session. Toggle via settings.STEP_UP_PROTECTED_SCOPES;
    the check itself lives in apps.accounts.permissions.RequiresStepUp so
    the same one-line addition covers Khata/Reports/Settings/Payroll/Owner
    Settings as those modules are built.
    """

    queryset = Customer.objects.select_related("organization", "created_by").all()
    permission_classes = [IsAuthenticated, IsSameOrganization, HasPermissionCode, RequiresStepUp]
    pagination_class = StandardResultsPagination
    step_up_scope = "customers" if "customers" in settings.STEP_UP_PROTECTED_SCOPES else None

    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["customer_code", "name", "company_name", "phone", "email", "city"]
    # current_balance is intentionally not sortable — it's a computed
    # SerializerMethodField (see serializers.py), not a real column, so
    # the DB has nothing to order by. Sorting by opening_balance (the
    # real column it's currently derived from) is the closest available
    # substitute until Sales/Khata make current_balance a genuine
    # aggregate worth indexing.
    ordering_fields = [
        "name",
        "customer_code",
        "category",
        "created_at",
        "credit_limit",
        "opening_balance",
        "city",
    ]
    ordering = ["name"]

    permission_code_map = {
        "list": "customer.view",
        "retrieve": "customer.view",
        "create": "customer.create",
        "update": "customer.update",
        "partial_update": "customer.update",
        "destroy": "customer.delete",
        "restore": "customer.delete",
    }

    def get_permissions(self):
        # HasPermissionCode (apps.core.permissions) reads
        # `view.required_permission_code`; set it per-action here rather
        # than duplicating that permission class per module.
        self.required_permission_code = self.permission_code_map.get(self.action)
        return super().get_permissions()

    def get_serializer_class(self):
        if self.action == "list":
            return CustomerListSerializer
        return CustomerSerializer

    def get_queryset(self):
        queryset = super().get_queryset()

        # Status/type/active filters are list-view conveniences only.
        # Detail actions (retrieve/update/destroy/restore) must still be
        # able to reach an archived customer by id — e.g. opening an
        # archived customer's profile, or restoring it — so they see the
        # full org-scoped queryset regardless of these query params.
        if self.action != "list":
            return queryset

        status_param = self.request.query_params.get("status", "active")
        if status_param == "archived":
            queryset = queryset.filter(is_deleted=True)
        elif status_param == "all":
            pass
        else:
            queryset = queryset.filter(is_deleted=False)

        customer_type = self.request.query_params.get("customer_type")
        if customer_type in (Customer.INDIVIDUAL, Customer.BUSINESS):
            queryset = queryset.filter(customer_type=customer_type)

        category = self.request.query_params.get("category")
        valid_categories = {choice for choice, _ in Customer.CATEGORY_CHOICES}
        if category in valid_categories:
            queryset = queryset.filter(category=category)

        is_active = self.request.query_params.get("is_active")
        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() in ("true", "1"))

        return queryset

    def perform_create(self, serializer):
        instance = serializer.save(
            organization_id=self.request.user.organization_id,
            created_by=self.request.user,
        )
        _write_audit_log(self.request, AuditLog.ACTION_CREATE, instance)

    def perform_update(self, serializer):
        before = _snapshot(serializer.instance)
        instance = serializer.save()
        _write_audit_log(self.request, AuditLog.ACTION_UPDATE, instance, before_value=before)

    def perform_destroy(self, instance):
        # "Delete" archives instead of removing the row (soft delete —
        # required so future Sales/Ledger records can keep referencing a
        # real customer). See Customer.soft_delete() / SoftDeleteModel.
        before = _snapshot(instance)
        instance.soft_delete(user=self.request.user)
        _write_audit_log(self.request, AuditLog.ACTION_UPDATE, instance, before_value=before)

    @action(detail=True, methods=["post"])
    def restore(self, request, pk=None):
        instance = self.get_object()
        before = _snapshot(instance)
        instance.is_deleted = False
        instance.deleted_at = None
        instance.deleted_by = None
        instance.save(update_fields=["is_deleted", "deleted_at", "deleted_by"])
        _write_audit_log(request, AuditLog.ACTION_UPDATE, instance, before_value=before)
        return Response(CustomerSerializer(instance).data, status=status.HTTP_200_OK)
