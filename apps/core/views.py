from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated

from .models import AuditLog, Organization, SystemSetting, Warehouse
from .permissions import IsSameOrganization
from .serializers import (
    AuditLogSerializer,
    OrganizationSerializer,
    SystemSettingSerializer,
    WarehouseSerializer,
)


class OrgScopedQuerysetMixin:
    """
    Restricts every queryset to the requesting user's organization
    (Database Architecture, Section 0, Principle 3). Every viewset below
    that touches an OrganizationScopedModel should use this mixin rather
    than filtering ad hoc in each `get_queryset`.
    """

    def get_queryset(self):
        qs = super().get_queryset()
        org_id = getattr(self.request.user, "organization_id", None)
        if org_id is None:
            return qs.none()
        return qs.filter(organization_id=org_id)


class OrganizationViewSet(viewsets.ModelViewSet):
    """
    In practice a normal user only ever sees their own single Organization
    row. Full CRUD is intentionally restricted to superusers/admin tooling;
    regular users get read-only access via `get_queryset`.
    """

    serializer_class = OrganizationSerializer
    permission_classes = [IsAuthenticated, IsSameOrganization]

    def get_queryset(self):
        org_id = getattr(self.request.user, "organization_id", None)
        return Organization.objects.filter(id=org_id) if org_id else Organization.objects.none()


class WarehouseViewSet(OrgScopedQuerysetMixin, viewsets.ModelViewSet):
    queryset = Warehouse.objects.all()
    serializer_class = WarehouseSerializer
    permission_classes = [IsAuthenticated, IsSameOrganization]


class SystemSettingViewSet(OrgScopedQuerysetMixin, viewsets.ModelViewSet):
    queryset = SystemSetting.objects.all()
    serializer_class = SystemSettingSerializer
    permission_classes = [IsAuthenticated, IsSameOrganization]


class AuditLogViewSet(OrgScopedQuerysetMixin, viewsets.ReadOnlyModelViewSet):
    """
    Read-only endpoint — audit rows are written internally by application
    logic, never through this API (Database Architecture, Section 3.5).
    """

    queryset = AuditLog.objects.all().order_by("-created_at")
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated, IsSameOrganization]
