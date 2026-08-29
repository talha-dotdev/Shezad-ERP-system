from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets
from rest_framework.permissions import IsAuthenticated

from apps.core.views import OrgScopedQuerysetMixin

from .models import Draft
from .serializers import DraftSerializer


class DraftViewSet(OrgScopedQuerysetMixin, viewsets.ModelViewSet):
    """
    Pre-handover fix (Problem 4 — "Automatic Draft System").

    GET    /api/v1/drafts/?module=sales&form_type=new_sale   — list this
           user's drafts for one form (what a "Drafts (2)" panel calls).
    POST   /api/v1/drafts/                                    — create
           (first autosave of a new draft).
    PATCH  /api/v1/drafts/{id}/                                — update
           (every subsequent debounced autosave).
    DELETE /api/v1/drafts/{id}/                                — discard
           (called once the real record is successfully submitted, or
           when the person explicitly deletes a draft from the list).

    Ownership (Problem 4, "DRAFT OWNERSHIP"): OrgScopedQuerysetMixin
    already restricts to the requester's organization; get_queryset
    below narrows it further to `user=request.user` specifically —
    two colleagues in the same organization must never see each other's
    drafts, only the organization-wide scoping OrgScopedQuerysetMixin
    gives every other viewset in the ERP is NOT sufficient here.
    """

    serializer_class = DraftSerializer
    permission_classes = [IsAuthenticated]
    queryset = Draft.objects.all()
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["module", "form_type", "record_id"]
    ordering_fields = ["updated_at", "created_at"]
    ordering = ["-updated_at"]

    def get_queryset(self):
        return super().get_queryset().filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user, organization=self.request.user.organization)
