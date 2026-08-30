"""
Serializers for the Backup & Recovery feature (Settings -> Backup &
Recovery). Kept in their own module rather than added to
apps/core/serializers.py so this additive feature stays easy to review as
one self-contained diff, matching how apps.reports keeps its own
serializers/exporters separate from apps.core's.
"""
import re

from django.conf import settings as django_settings
from rest_framework import serializers

from apps.core.models import BackupRecord, RestoreRecord
from apps.core.settings_registry import SETTINGS_REGISTRY

_TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")

_FREQUENCY_CHOICES = SETTINGS_REGISTRY["backup.frequency"]["choices"]
_DAY_CHOICES = SETTINGS_REGISTRY["backup.day_of_week"]["choices"]
_RETENTION_CHOICES = SETTINGS_REGISTRY["backup.retention_days"]["choices"]


class BackupSettingsSerializer(serializers.Serializer):
    """
    Validates the owner-configurable backup policy before it's written
    through apps.core.settings_registry.set_setting_value() into the
    existing org-scoped SystemSetting table (see apps.core.backup_views.
    BackupSettingsView) -- this serializer never touches the database
    itself, it only validates shape/values.
    """

    enabled = serializers.BooleanField()
    frequency = serializers.ChoiceField(choices=_FREQUENCY_CHOICES)
    time = serializers.CharField()
    day_of_week = serializers.ChoiceField(choices=_DAY_CHOICES, required=False, allow_null=True)
    retention_days = serializers.ChoiceField(choices=_RETENTION_CHOICES)

    def validate_time(self, value):
        if not _TIME_RE.match(value or ""):
            raise serializers.ValidationError("Use 24-hour HH:MM, e.g. 02:00.")
        return value

    def validate(self, attrs):
        if attrs.get("frequency") == "weekly" and not attrs.get("day_of_week"):
            raise serializers.ValidationError(
                {"day_of_week": "Required when frequency is weekly."}
            )
        return attrs


class BackupRecordSerializer(serializers.ModelSerializer):
    file_size_display = serializers.SerializerMethodField()
    duration_seconds = serializers.ReadOnlyField()
    triggered_by_name = serializers.CharField(source="triggered_by.full_name", read_only=True, default=None)
    can_download = serializers.SerializerMethodField()

    class Meta:
        model = BackupRecord
        fields = [
            "id",
            "backup_type",
            "status",
            "started_at",
            "completed_at",
            "duration_seconds",
            "file_size_bytes",
            "file_size_display",
            "error_message",
            "triggered_by_name",
            "can_download",
            "created_at",
        ]
        read_only_fields = fields

    def get_file_size_display(self, obj):
        size = obj.file_size_bytes
        if not size:
            return None
        for unit in ("B", "KB", "MB", "GB"):
            if size < 1024 or unit == "GB":
                return f"{size:.1f} {unit}" if unit != "B" else f"{size} B"
            size /= 1024
        return None

    def get_can_download(self, obj):
        return obj.status == BackupRecord.STATUS_SUCCESSFUL and bool(obj.storage_key)


class BackupUploadSerializer(serializers.Serializer):
    """
    Validates an Owner-uploaded external .dump file (Restore -> "Upload a
    backup") before it's ever written to storage. Deliberately does NOT
    trust the filename/extension -- see BackupUploadView, which also runs
    BackupService.validate_backup_file() (magic bytes + `pg_restore
    --list`) on the actual bytes after this serializer passes; this
    serializer only guards the things that are cheap to check before
    spending any disk I/O (presence, size).
    """

    file = serializers.FileField()

    def validate_file(self, value):
        max_bytes = getattr(django_settings, "MAX_BACKUP_UPLOAD_SIZE_MB", 500) * 1024 * 1024
        if value.size <= 0:
            raise serializers.ValidationError("The uploaded file is empty.")
        if value.size > max_bytes:
            raise serializers.ValidationError(
                f"File is too large (max {getattr(django_settings, 'MAX_BACKUP_UPLOAD_SIZE_MB', 500)} MB)."
            )
        return value


class RestoreInitiateSerializer(serializers.Serializer):
    """Body for POST /v1/core/backups/restores/ -- just which backup to
    restore FROM. Everything else (safety backup, validation, schema
    scoping) is decided server-side, never by the client."""

    backup_id = serializers.UUIDField()


class RestoreRecordSerializer(serializers.ModelSerializer):
    duration_seconds = serializers.ReadOnlyField()
    initiated_by_name = serializers.CharField(source="initiated_by.full_name", read_only=True, default=None)
    source_backup = BackupRecordSerializer(read_only=True)
    safety_backup = BackupRecordSerializer(read_only=True)

    class Meta:
        model = RestoreRecord
        fields = [
            "id",
            "status",
            "source_backup",
            "safety_backup",
            "initiated_by_name",
            "started_at",
            "completed_at",
            "duration_seconds",
            "error_message",
            "created_at",
        ]
        read_only_fields = fields
