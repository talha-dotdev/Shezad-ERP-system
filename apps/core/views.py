from django.conf import settings as django_settings
from rest_framework import viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import RequiresStepUp

from .branding import resolve_logo_url
from .models import AuditLog, Organization, SystemSetting, Warehouse
from .permissions import IsOwnerSettingsOrReadOnly, IsSameOrganization
from .permissions import SETTINGS_PERMISSION_CODE
from .permissions import HasPermissionCode
from .serializers import (
    AuditLogSerializer,
    OrganizationSerializer,
    SystemSettingSerializer,
    WarehouseSerializer,
)
from .settings_registry import SETTINGS_REGISTRY, get_settings_bulk, set_setting_value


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
    row. Every authenticated user in the org can still read it (unchanged);
    Settings module (Phase 1) narrows write access from "superusers only"
    to "superusers OR security.owner_settings holders" via
    IsOwnerSettingsOrReadOnly, so an Owner can edit the Company Profile
    (name/address/phone/email/logo/currency/timezone) through the API.
    Create/delete remain superuser-only, same as before this change.

    Also stacks RequiresStepUp("settings") — same re-authentication
    pattern as Customers/Sales (apps/customers/views.py,
    apps/sales/views.py) — active only once "settings" is added to
    settings.STEP_UP_PROTECTED_SCOPES (off by default, alongside
    "customers,sales", so existing deployments aren't newly locked out
    until that env value is deliberately changed).
    """

    serializer_class = OrganizationSerializer
    permission_classes = [IsAuthenticated, IsSameOrganization, IsOwnerSettingsOrReadOnly, RequiresStepUp]
    step_up_scope = "settings" if "settings" in django_settings.STEP_UP_PROTECTED_SCOPES else None

    def get_queryset(self):
        org_id = getattr(self.request.user, "organization_id", None)
        return Organization.objects.filter(id=org_id) if org_id else Organization.objects.none()

    def get_serializer_context(self):
        # OrganizationSerializer.get_logo_url() needs the request to build
        # an absolute URL.
        context = super().get_serializer_context()
        context["request"] = self.request
        return context


class PublicBrandingView(APIView):
    """
    Unauthenticated company-branding endpoint (Logo fix — Issue 4: Login
    page logo). The Login/Forgot-Password/Reset-Password/2FA screens
    render before a session exists, so they can't call
    OrganizationViewSet (IsAuthenticated) the way the rest of the app
    does. This exposes nothing beyond what an unauthenticated visitor
    already sees on the login screen itself (company name + logo);
    everything else on Organization stays behind auth as before.

    Deliberately reads the same single Organization row every other
    branding consumer reads (V1 is single-tenant — see
    apps.core.models.Organization's docstring) via resolve_logo_url(), so
    Sidebar/Login/Reports/PDF letterheads can never disagree about which
    logo is "the" company logo (Single Source of Truth requirement).
    """

    permission_classes = [AllowAny]

    def get(self, request):
        # Logo fix (data issue found in testing): a dev/test DB can end up
        # with more than one Organization row (e.g. a leftover row from
        # trying a signup/onboarding flow) even though V1 is designed to
        # be single-tenant. A blind .first() then has a 50/50 chance of
        # picking the wrong one — which is exactly what happened here
        # ("Sudais Enterprise" with no logo, instead of "Shezad
        # Enterprise" with one). Prefer whichever active org actually has
        # a logo set, since that's the one branding is meaningful for;
        # only fall back to "just pick one" if none do.
        organization = (
            Organization.objects.filter(is_active=True).exclude(logo="").exclude(logo__isnull=True).first()
            or Organization.objects.filter(is_active=True).first()
            or Organization.objects.first()
        )
        if organization is None:
            return Response({"name": "", "logo_url": None})
        return Response({
            "name": organization.name,
            "logo_url": resolve_logo_url(organization, request),
        })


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

    queryset = AuditLog.objects.all().select_related("actor").order_by("-created_at")
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated, IsSameOrganization]


class SettingsSummaryView(APIView):
    """
    Settings module (Phase 1+) — one endpoint the Settings UI uses to render
    every registered, module-specific setting (numbering prefixes, document
    footer text, default payment methods, etc. — see
    apps.core.settings_registry.SETTINGS_REGISTRY) as human-readable form
    controls, without exposing raw SystemSetting key/value editing.

    Read access is any authenticated org member (GET) — same reasoning as
    OrganizationViewSet's read side: other modules' create-forms need to
    resolve non-secret defaults like "inventory.default_reorder_level" or
    "employees.default_payment_frequency" for people who aren't Owners
    (e.g. a Manager adding an item). None of these values are sensitive.
    Writes (PATCH) require "security.owner_settings", matching how the
    Settings *page* itself is gated everywhere else (Sidebar/App.jsx via
    RequirePermission, StepUpGuard scope="settings") — only OWNER holds
    that code by default (see apps.accounts.roles).
    """

    permission_classes = [IsAuthenticated]

    def _organization(self, request):
        return getattr(request.user, "organization", None)

    def get(self, request):
        organization = self._organization(request)
        values = get_settings_bulk(organization)
        payload = [
            {
                "key": key,
                "value": values.get(key),
                "label": meta.get("label", key),
                "help_text": meta.get("help_text", ""),
                "category": meta.get("category", "other"),
                "type": meta.get("type", "string"),
                "choices": meta.get("choices"),
            }
            for key, meta in SETTINGS_REGISTRY.items()
        ]
        return Response(payload)

    def patch(self, request):
        if not (
            getattr(request.user, "is_superuser", False)
            or request.user.has_permission_code(SETTINGS_PERMISSION_CODE)
        ):
            return Response(
                {"detail": "Only an Owner (security.owner_settings) can modify Settings."}, status=403
            )

        organization = self._organization(request)
        if organization is None:
            return Response({"detail": "No organization for this user."}, status=400)

        updates = request.data if isinstance(request.data, dict) else {}
        unknown = [key for key in updates if key not in SETTINGS_REGISTRY]
        if unknown:
            return Response({"detail": f"Unknown setting key(s): {unknown}"}, status=400)

        for key, value in updates.items():
            set_setting_value(organization, key, value)

        return Response(get_settings_bulk(organization, list(updates.keys())))
