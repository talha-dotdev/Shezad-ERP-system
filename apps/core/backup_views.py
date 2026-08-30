"""
API views for the Backup & Recovery feature (Settings -> Backup &
Recovery). Kept in their own module for the same reason as
backup_serializers.py -- an additive, self-contained diff.

Every view below:
  - requires authentication + the existing "security.owner_settings"
    permission code for anything that reads/writes policy or triggers a
    backup (apps.core.permissions.SETTINGS_PERMISSION_CODE) -- the same
    code that already gates the rest of the Settings page. No new
    permission code is invented.
  - is implicitly organization-scoped: every queryset filters on
    request.user.organization_id, and BackupRecordViewSet additionally
    stacks IsSameOrganization as an object-level safety net (matching
    WarehouseViewSet/SystemSettingViewSet elsewhere in this file's
    sibling apps/core/views.py).
  - stacks RequiresStepUp(scope="settings") -- the same re-authentication
    scope already used by OrganizationViewSet, so turning on
    STEP_UP_PROTECTED_SCOPES=settings in .env protects Backup & Recovery
    too, with no extra configuration.
"""
import os
import tempfile
import threading

from django.conf import settings as django_settings
from django.utils import timezone as dj_timezone
from rest_framework import mixins, permissions as drf_permissions
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import RequiresStepUp, require_owner_verification
from apps.accounts.sensitive_actions import RESTORE_DATABASE

from .backup.service import BackupService, get_backup_config, get_next_scheduled_run
from .backup.storage import BackupStorageError, get_backup_storage, new_backup_filename
from .backup_serializers import (
    BackupRecordSerializer,
    BackupSettingsSerializer,
    BackupUploadSerializer,
    RestoreInitiateSerializer,
    RestoreRecordSerializer,
)
from .models import BackupRecord, RestoreRecord
from .pagination import StandardResultsPagination
from .permissions import IsSameOrganization, SETTINGS_PERMISSION_CODE
from .settings_registry import set_setting_value

_service = BackupService()


def _require_owner(request):
    if getattr(request.user, "is_superuser", False):
        return
    if not request.user.has_permission_code(SETTINGS_PERMISSION_CODE):
        raise PermissionDenied("Only an Owner (security.owner_settings) can manage database backups.")


def _require_organization(request):
    organization = getattr(request.user, "organization", None)
    if organization is None:
        raise NotFound("No organization for this user.")
    return organization


class BackupSettingsView(APIView):
    """
    GET  -> resolved backup policy for the caller's organization
            (defaults from apps.core.settings_registry when nothing has
            been saved yet).
    PATCH -> validates and saves a full policy update. Owner-only, same
             gate as every other Settings write in this app.
    """

    permission_classes = [drf_permissions.IsAuthenticated, RequiresStepUp]
    step_up_scope = "settings" if "settings" in django_settings.STEP_UP_PROTECTED_SCOPES else None

    def get(self, request):
        organization = _require_organization(request)
        cfg = get_backup_config(organization)
        return Response(cfg)

    def patch(self, request):
        _require_owner(request)
        organization = _require_organization(request)

        serializer = BackupSettingsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated = serializer.validated_data

        # day_of_week is optional on the serializer (only required when
        # frequency=weekly, enforced by validate() above) -- fall back to
        # the registry default rather than writing None when the owner
        # picks "Daily" and simply never touched the Weekly Day control.
        day_of_week = validated.get("day_of_week") or get_backup_config(organization)["day_of_week"]

        set_setting_value(organization, "backup.enabled", validated["enabled"])
        set_setting_value(organization, "backup.frequency", validated["frequency"])
        set_setting_value(organization, "backup.time", validated["time"])
        set_setting_value(organization, "backup.day_of_week", day_of_week)
        set_setting_value(organization, "backup.retention_days", validated["retention_days"])

        return Response(get_backup_config(organization))


class BackupStatusView(APIView):
    """Last backup, last successful backup, and next scheduled run --
    everything the Settings -> Backup & Recovery status panel needs in
    one call. Read access matches BackupRecordViewSet (any authenticated
    org member may view status; only Owner may change policy or trigger
    a backup -- mirrors how SettingsSummaryView splits GET vs PATCH)."""

    permission_classes = [drf_permissions.IsAuthenticated]

    def get(self, request):
        organization = _require_organization(request)
        result = _service.get_backup_status(organization)
        cfg = get_backup_config(organization)
        return Response({
            "last_backup": BackupRecordSerializer(result["last_backup"]).data if result["last_backup"] else None,
            "last_successful_backup": (
                BackupRecordSerializer(result["last_successful_backup"]).data
                if result["last_successful_backup"] else None
            ),
            "next_scheduled_at": result["next_scheduled_at"],
            "automatic_backups_enabled": bool(cfg.get("enabled")),
        })


class BackupRunView(APIView):
    """
    POST -> "Backup Now". Owner-only. Creates a BackupRecord immediately
    (status="pending") and runs the actual pg_dump/upload on a background
    thread so this request returns right away (202) rather than blocking
    for however long the backup takes -- the frontend then polls
    /backups/<id>/ or /backups/ for the status to flip to
    successful/failed, exactly as the module brief specifies.
    """

    permission_classes = [drf_permissions.IsAuthenticated, RequiresStepUp]
    step_up_scope = "settings" if "settings" in django_settings.STEP_UP_PROTECTED_SCOPES else None

    def post(self, request):
        _require_owner(request)
        organization = _require_organization(request)

        # Avoid piling up concurrent manual runs for the same org if the
        # owner double-clicks or refreshes -- one running/pending backup
        # at a time is enough, and a stuck "running" row would otherwise
        # block every future check forever, so only PENDING is checked
        # (an actually-running one still legitimately blocks a second
        # click for a few seconds, which is fine).
        already_running = BackupRecord.objects.filter(
            organization=organization,
            status__in=[BackupRecord.STATUS_PENDING, BackupRecord.STATUS_RUNNING],
        ).exists()
        if already_running:
            return Response(
                {"detail": "A backup is already in progress. Please wait for it to finish."},
                status=status.HTTP_409_CONFLICT,
            )

        record = BackupRecord.objects.create(
            organization=organization,
            backup_type=BackupRecord.TYPE_MANUAL,
            status=BackupRecord.STATUS_PENDING,
            triggered_by=request.user,
        )

        def _run():
            # Deliberately re-fetches the org/record inside the thread
            # rather than sharing the request-bound ORM objects across
            # threads -- Django DB connections are not safe to share
            # between threads.
            from .models import BackupRecord as _BackupRecord
            from .models import Organization as _Organization

            org = _Organization.objects.get(pk=organization.id)
            rec = _BackupRecord.objects.get(pk=record.id)
            _service._execute(rec, org)  # noqa: SLF001 -- internal reuse within the same app, record already created

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()

        return Response(BackupRecordSerializer(record).data, status=status.HTTP_202_ACCEPTED)


class BackupRecordViewSet(viewsets.ReadOnlyModelViewSet):
    """
    GET /backups/          -> paginated backup history for the caller's org
    GET /backups/<id>/     -> one backup record
    GET /backups/<id>/download/ -> the actual backup file (Owner-only)

    Read-only by design -- BackupRecord rows are only ever created/updated
    by BackupService (via BackupRunView or the scheduler command), never
    directly through this API.
    """

    serializer_class = BackupRecordSerializer
    permission_classes = [drf_permissions.IsAuthenticated, IsSameOrganization]
    # AuditLogViewSet/OrganizationViewSet/WarehouseViewSet (this file's
    # other viewsets) use the project-wide default pagination (plain
    # PageNumberPagination, no client-controlled page size). Backup
    # history opts into the richer envelope apps.customers already uses
    # instead, so the Settings -> Backup & Recovery table's page size is
    # actually configurable from the frontend rather than silently fixed
    # at the global PAGE_SIZE=25.
    pagination_class = StandardResultsPagination

    def get_queryset(self):
        org_id = getattr(self.request.user, "organization_id", None)
        if org_id is None:
            return BackupRecord.objects.none()
        return BackupRecord.objects.filter(organization_id=org_id).order_by("-created_at")

    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        _require_owner(request)
        record = self.get_object()  # already org-scoped via get_queryset() + IsSameOrganization

        if record.status != BackupRecord.STATUS_SUCCESSFUL or not record.storage_key:
            raise NotFound("This backup is not available for download.")

        from .backup.storage import get_backup_storage

        storage = get_backup_storage()

        signed_url = storage.get_download_url(record.storage_key)
        if signed_url:
            # Object-storage backend -- redirect the owner straight to a
            # short-lived signed URL rather than proxying the (potentially
            # large) file through the Django app.
            return Response({"download_url": signed_url})

        # Local-storage backend -- stream the file through the app itself,
        # still fully permission- and organization-checked above.
        try:
            file_obj = storage.open_stream(record.storage_key)
        except BackupStorageError:
            raise NotFound("This backup file is no longer available.")

        from django.http import FileResponse

        filename = f"backup-{record.created_at:%Y%m%d-%H%M}.dump"
        response = FileResponse(file_obj, content_type="application/octet-stream")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response


class BackupUploadView(APIView):
    """
    POST /v1/core/backups/upload/ -- Restore -> "Upload a backup". Owner-
    only. Accepts a single multipart file, validates it (size cap via
    BackupUploadSerializer, then magic-bytes + `pg_restore --list`
    structural check via the same BackupService.validate_backup_file()
    used again at actual restore time), and -- only once validated --
    stores it through the existing local/S3 storage backend and creates
    a BackupRecord(backup_type="uploaded", status="successful") so it
    shows up in the same Backup History/Restore source list as any
    scheduled or manual backup. Never trusts the filename/extension: the
    validation above reads the actual bytes.
    """

    permission_classes = [drf_permissions.IsAuthenticated, RequiresStepUp]
    step_up_scope = "settings" if "settings" in django_settings.STEP_UP_PROTECTED_SCOPES else None
    parser_classes = [MultiPartParser]

    def post(self, request):
        _require_owner(request)
        organization = _require_organization(request)

        serializer = BackupUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        uploaded_file = serializer.validated_data["file"]

        # Written to a private temp path first (never inside any
        # frontend/static/media-served directory) so BackupService can
        # validate the actual bytes and, once accepted, hand the same
        # path straight to storage.save() -- avoids loading the whole
        # file into memory twice.
        fd, tmp_path = tempfile.mkstemp(prefix="shezad-upload-", suffix=".dump")
        try:
            with os.fdopen(fd, "wb") as destination:
                for chunk in uploaded_file.chunks():
                    destination.write(chunk)

            try:
                _service.validate_backup_file(tmp_path)
            except Exception:
                raise ValidationError({"file": "This does not look like a valid PostgreSQL backup file."})

            filename = new_backup_filename()
            stored = get_backup_storage().save(
                organization_id=organization.id, local_file_path=tmp_path, filename=filename,
            )
            tmp_path = None  # storage.save() took ownership (moved/uploaded it)
        except BackupStorageError:
            raise ValidationError({"file": "Could not store the uploaded backup. Please try again."})
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

        record = BackupRecord.objects.create(
            organization=organization,
            backup_type=BackupRecord.TYPE_UPLOADED,
            status=BackupRecord.STATUS_SUCCESSFUL,
            triggered_by=request.user,
            storage_key=stored.storage_key,
            file_size_bytes=stored.file_size_bytes,
            started_at=dj_timezone.now(),
            completed_at=dj_timezone.now(),
        )
        return Response(BackupRecordSerializer(record).data, status=status.HTTP_201_CREATED)


class RestoreRecordViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.CreateModelMixin, viewsets.GenericViewSet,
):
    """
    GET  /backups/restores/       -> paginated restore history for the caller's org
    GET  /backups/restores/<id>/  -> one restore record (poll this while it's in progress)
    POST /backups/restores/       -> start a restore. Owner-only + Owner-OTP
                                      (apps.accounts.sensitive_actions.RESTORE_DATABASE) +
                                      BACKUP_RESTORE_ENABLED must be on.

    No update/destroy -- a RestoreRecord is only ever written by
    BackupService.run_restore(), never edited or deleted through this API.
    """

    serializer_class = RestoreRecordSerializer
    permission_classes = [drf_permissions.IsAuthenticated, IsSameOrganization]
    pagination_class = StandardResultsPagination

    def get_queryset(self):
        org_id = getattr(self.request.user, "organization_id", None)
        if org_id is None:
            return RestoreRecord.objects.none()
        return (
            RestoreRecord.objects.filter(organization_id=org_id)
            .select_related("source_backup", "safety_backup", "initiated_by")
            .order_by("-created_at")
        )

    def create(self, request, *args, **kwargs):
        _require_owner(request)
        organization = _require_organization(request)

        if not getattr(django_settings, "BACKUP_RESTORE_ENABLED", False):
            return Response(
                {"detail": "Database restore is not enabled on this server."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        serializer = RestoreInitiateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        backup_id = serializer.validated_data["backup_id"]

        try:
            source_backup = BackupRecord.objects.get(pk=backup_id, organization=organization)
        except BackupRecord.DoesNotExist:
            raise NotFound("Backup not found.")

        if source_backup.status != BackupRecord.STATUS_SUCCESSFUL:
            raise ValidationError({"backup_id": "Only a successful backup can be restored."})

        # Owner-OTP -- Phase 9 Sensitive Actions. Bound to this exact
        # backup id: picking a different backup after requesting a code
        # invalidates it, same pattern as ADD_OPENING_STOCK/BELOW_COST_SALE
        # (see apps/accounts/sensitive_actions.py). Raises
        # OwnerVerificationRequired (a 403 the frontend's
        # useOwnerVerifiedAction hook already knows how to handle) unless
        # a valid X-Owner-Verification-Token header for (this user, this
        # action, this backup id) is present.
        require_owner_verification(request, RESTORE_DATABASE, target_id=source_backup.id)

        already_in_progress = RestoreRecord.objects.filter(
            organization=organization,
            status__in=[
                RestoreRecord.STATUS_PENDING, RestoreRecord.STATUS_VALIDATING,
                RestoreRecord.STATUS_SAFETY_BACKUP, RestoreRecord.STATUS_RESTORING,
            ],
        ).exists()
        if already_in_progress:
            return Response(
                {"detail": "A restore is already in progress. Please wait for it to finish."},
                status=status.HTTP_409_CONFLICT,
            )

        restore_record = RestoreRecord.objects.create(
            organization=organization,
            source_backup=source_backup,
            initiated_by=request.user,
            status=RestoreRecord.STATUS_PENDING,
        )

        def _run():
            # Same reasoning as BackupRunView._run() -- fresh ORM
            # objects inside the background thread, never the
            # request-bound ones (Django DB connections aren't
            # thread-safe to share).
            from .models import RestoreRecord as _RestoreRecord

            rec = _RestoreRecord.objects.select_related("organization", "source_backup").get(
                pk=restore_record.id
            )
            _service.run_restore(rec)

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()

        return Response(RestoreRecordSerializer(restore_record).data, status=status.HTTP_202_ACCEPTED)
