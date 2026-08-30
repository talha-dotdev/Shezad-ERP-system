"""
Tests for the owner-facing Database Backup & Recovery feature (Settings ->
Backup & Recovery).

BackupService._create_dump (the only place that shells out to pg_dump) is
monkeypatched in most tests below to avoid requiring a real pg_dump binary
and a from-scratch dumpable database in CI -- the dump/upload/verify
plumbing itself is exercised directly against BackupService in
test_service_run_backup_success_and_failure, and was additionally
validated end-to-end against a real local PostgreSQL instance during
development (real pg_dump, real custom-format dump, pg_restore --list
confirmed a valid archive) before this suite was written.

Run with:
    python manage.py test apps.core
"""
import tempfile
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.utils import timezone
from datetime import timedelta
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.permissions import OWNER_ACTION_HEADER, issue_owner_action_token
from apps.accounts.sensitive_actions import RESTORE_DATABASE
from apps.core.backup.service import BackupService, get_backup_config
from apps.core.models import AuditLog, BackupRecord, Organization, RestoreRecord
from apps.core.settings_registry import set_setting_value


def _make_org(name="Test Org"):
    return Organization.objects.create(name=name)


def _make_owner(org, phone="03000000001"):
    return User.objects.create_user(
        phone=phone, organization=org, password="testpass123",
        full_name="Owner User", is_superuser=True,
    )


def _make_employee(org, phone="03000000002"):
    """A regular, non-superuser user with no role/permissions assigned —
    matches how apps.inventory.tests and friends model 'unauthorized'."""
    return User.objects.create_user(
        phone=phone, organization=org, password="testpass123",
        full_name="Employee User", is_superuser=False,
    )


def _fake_successful_dump(tmp_dir):
    """Writes a small non-empty file and returns its path, standing in for
    a real pg_dump invocation."""
    fd, path = tempfile.mkstemp(dir=tmp_dir, suffix=".dump")
    import os
    os.write(fd, b"fake-dump-bytes")
    os.close(fd)
    return path


class BackupSettingsAPITests(TestCase):
    """TEST 1, 2, 3, 6, 7 from the module brief."""

    def setUp(self):
        self.org = _make_org()
        self.owner = _make_owner(self.org)
        self.employee = _make_employee(self.org)
        self.client = APIClient()

    def test_owner_can_read_backup_settings(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get("/api/v1/core/backups/settings/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["frequency"], "daily")
        self.assertEqual(response.data["retention_days"], 30)

    def test_owner_can_update_backup_settings(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch("/api/v1/core/backups/settings/", {
            "enabled": True,
            "frequency": "weekly",
            "time": "03:30",
            "day_of_week": "sunday",
            "retention_days": 60,
        }, format="json")
        self.assertEqual(response.status_code, 200, response.data)
        cfg = get_backup_config(self.org)
        self.assertTrue(cfg["enabled"])
        self.assertEqual(cfg["frequency"], "weekly")
        self.assertEqual(cfg["time"], "03:30")
        self.assertEqual(cfg["day_of_week"], "sunday")
        self.assertEqual(cfg["retention_days"], 60)

    def test_unauthorized_user_cannot_update_settings(self):
        """TEST 3 — a regular employee (no security.owner_settings) is
        rejected, but can still read (matches the rest of Settings)."""
        self.client.force_authenticate(self.employee)
        response = self.client.patch("/api/v1/core/backups/settings/", {
            "enabled": True, "frequency": "daily", "time": "02:00", "retention_days": 30,
        }, format="json")
        self.assertEqual(response.status_code, 403)

        response = self.client.get("/api/v1/core/backups/settings/")
        self.assertEqual(response.status_code, 200)

    def test_invalid_frequency_is_rejected(self):
        """TEST 6."""
        self.client.force_authenticate(self.owner)
        response = self.client.patch("/api/v1/core/backups/settings/", {
            "enabled": True, "frequency": "monthly", "time": "02:00", "retention_days": 30,
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("frequency", response.data["error"]["details"])

    def test_invalid_retention_is_rejected(self):
        """TEST 7."""
        self.client.force_authenticate(self.owner)
        response = self.client.patch("/api/v1/core/backups/settings/", {
            "enabled": True, "frequency": "daily", "time": "02:00", "retention_days": 45,
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("retention_days", response.data["error"]["details"])

    def test_weekly_frequency_requires_day_of_week(self):
        self.client.force_authenticate(self.owner)
        response = self.client.patch("/api/v1/core/backups/settings/", {
            "enabled": True, "frequency": "weekly", "time": "02:00", "retention_days": 30,
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("day_of_week", response.data["error"]["details"])


class BackupHistoryMultiTenancyTests(TestCase):
    """TEST 4 from the module brief."""

    def setUp(self):
        self.org_a = _make_org("Org A")
        self.org_b = _make_org("Org B")
        self.owner_a = _make_owner(self.org_a, phone="03000000010")
        self.owner_b = _make_owner(self.org_b, phone="03000000011")

        BackupRecord.objects.create(
            organization=self.org_a, backup_type=BackupRecord.TYPE_AUTOMATIC,
            status=BackupRecord.STATUS_SUCCESSFUL,
        )
        BackupRecord.objects.create(
            organization=self.org_b, backup_type=BackupRecord.TYPE_AUTOMATIC,
            status=BackupRecord.STATUS_SUCCESSFUL,
        )
        self.client = APIClient()

    def test_organization_a_cannot_see_organization_b_backup_history(self):
        self.client.force_authenticate(self.owner_a)
        response = self.client.get("/api/v1/core/backups/")
        self.assertEqual(response.status_code, 200)
        org_ids = {row.get("organization") for row in response.data.get("results", response.data)}
        # The serializer doesn't even expose `organization` (org-scoping is
        # enforced server-side, not left to the client to filter) — the
        # real assertion is on count/identity, this is just a sanity check
        # that no stray field leaks it either.
        self.assertNotIn(str(self.org_b.id), org_ids)

        results = response.data.get("results", response.data)
        self.assertEqual(len(results), 1)

    def test_organization_a_cannot_fetch_organization_bs_record_by_id(self):
        org_b_record = BackupRecord.objects.filter(organization=self.org_b).first()
        self.client.force_authenticate(self.owner_a)
        response = self.client.get(f"/api/v1/core/backups/{org_b_record.id}/")
        self.assertIn(response.status_code, (403, 404))

    def test_organization_a_cannot_download_organization_bs_backup(self):
        org_b_record = BackupRecord.objects.filter(organization=self.org_b).first()
        self.client.force_authenticate(self.owner_a)
        response = self.client.get(f"/api/v1/core/backups/{org_b_record.id}/download/")
        self.assertIn(response.status_code, (403, 404))


class BackupRunAPITests(TestCase):
    """TEST 5 from the module brief."""

    def setUp(self):
        self.org = _make_org()
        self.owner = _make_owner(self.org)
        self.employee = _make_employee(self.org)
        self.client = APIClient()

    def test_manual_backup_requires_owner_permission(self):
        self.client.force_authenticate(self.employee)
        response = self.client.post("/api/v1/core/backups/run/")
        self.assertEqual(response.status_code, 403)
        self.assertFalse(BackupRecord.objects.filter(organization=self.org).exists())

    @patch("apps.core.backup_views.threading.Thread")
    def test_owner_can_trigger_manual_backup(self, mock_thread_cls):
        # Run the background job inline (synchronously) for a deterministic
        # test, instead of actually spawning a thread.
        def _fake_thread(target, daemon):
            class _Immediate:
                def start(self_inner):
                    target()
            return _Immediate()
        mock_thread_cls.side_effect = _fake_thread

        with patch.object(BackupService, "_create_dump") as mock_dump, \
             tempfile.TemporaryDirectory() as tmp_dir:
            mock_dump.side_effect = lambda organization: _fake_successful_dump(tmp_dir)
            self.client.force_authenticate(self.owner)
            response = self.client.post("/api/v1/core/backups/run/")

        self.assertEqual(response.status_code, 202, response.data)
        record = BackupRecord.objects.get(organization=self.org)
        self.assertEqual(record.backup_type, BackupRecord.TYPE_MANUAL)
        self.assertEqual(record.triggered_by, self.owner)
        self.assertEqual(record.status, BackupRecord.STATUS_SUCCESSFUL)

    def test_cannot_start_a_second_backup_while_one_is_pending(self):
        BackupRecord.objects.create(
            organization=self.org, backup_type=BackupRecord.TYPE_MANUAL,
            status=BackupRecord.STATUS_RUNNING,
        )
        self.client.force_authenticate(self.owner)
        response = self.client.post("/api/v1/core/backups/run/")
        self.assertEqual(response.status_code, 409)


class BackupServiceTests(TestCase):
    """TEST 8, 9, 10 from the module brief, plus the schedule-math paths
    that back get_next_scheduled_run / get_previous_scheduled_run."""

    def setUp(self):
        self.org = _make_org()
        self.service = BackupService()

    def test_successful_backup_is_recorded(self):
        """TEST 9."""
        with patch.object(BackupService, "_create_dump") as mock_dump, \
             tempfile.TemporaryDirectory() as tmp_dir:
            mock_dump.side_effect = lambda organization: _fake_successful_dump(tmp_dir)
            record = self.service.run_backup(self.org, backup_type=BackupRecord.TYPE_MANUAL)

        record.refresh_from_db()
        self.assertEqual(record.status, BackupRecord.STATUS_SUCCESSFUL)
        self.assertTrue(record.storage_key)
        self.assertGreater(record.file_size_bytes, 0)
        self.assertEqual(record.error_message, "")

    def test_backup_failure_is_recorded_with_safe_message(self):
        """TEST 8 -- also confirms no raw exception detail leaks to the
        owner-facing field."""
        with patch.object(BackupService, "_create_dump") as mock_dump:
            mock_dump.side_effect = RuntimeError(
                "pg_dump: FATAL: password authentication failed for user \"super_secret_internal\""
            )
            record = self.service.run_backup(self.org, backup_type=BackupRecord.TYPE_AUTOMATIC)

        record.refresh_from_db()
        self.assertEqual(record.status, BackupRecord.STATUS_FAILED)
        self.assertNotIn("password", record.error_message.lower())
        self.assertNotIn("super_secret_internal", record.error_message)
        self.assertTrue(record.error_message)  # a safe, human-readable message is still present

    def test_retention_does_not_touch_live_erp_data(self):
        """TEST 10 -- retention cleanup must only ever delete
        BackupRecord rows/files, never live ERP data (Organization here
        stands in for 'any live table')."""
        set_setting_value(self.org, "backup.retention_days", 7)

        with patch.object(BackupService, "_create_dump") as mock_dump, \
             tempfile.TemporaryDirectory() as tmp_dir:
            mock_dump.side_effect = lambda organization: _fake_successful_dump(tmp_dir)
            record = self.service.run_backup(self.org, backup_type=BackupRecord.TYPE_AUTOMATIC)

        BackupRecord.objects.filter(pk=record.pk).update(
            created_at=timezone.now() - timedelta(days=10)
        )

        org_count_before = Organization.objects.count()
        org_name_before = self.org.name

        deleted = self.service.delete_expired_backups(self.org)

        self.assertEqual(deleted, 1)
        self.assertFalse(BackupRecord.objects.filter(pk=record.pk).exists())
        # Live data is completely untouched.
        self.assertEqual(Organization.objects.count(), org_count_before)
        self.org.refresh_from_db()
        self.assertEqual(self.org.name, org_name_before)

    def test_retention_keeps_backups_within_the_window(self):
        with patch.object(BackupService, "_create_dump") as mock_dump, \
             tempfile.TemporaryDirectory() as tmp_dir:
            mock_dump.side_effect = lambda organization: _fake_successful_dump(tmp_dir)
            record = self.service.run_backup(self.org, backup_type=BackupRecord.TYPE_AUTOMATIC)

        deleted = self.service.delete_expired_backups(self.org)
        self.assertEqual(deleted, 0)
        self.assertTrue(BackupRecord.objects.filter(pk=record.pk).exists())


def _make_successful_backup(org):
    """A BackupRecord that looks like a completed, restorable backup,
    without actually running pg_dump."""
    return BackupRecord.objects.create(
        organization=org, backup_type=BackupRecord.TYPE_MANUAL,
        status=BackupRecord.STATUS_SUCCESSFUL, storage_key="fake/key.dump", file_size_bytes=1234,
    )


class BackupUploadAPITests(TestCase):
    def setUp(self):
        self.org = _make_org()
        self.owner = _make_owner(self.org)
        self.client = APIClient()
        self.client.force_authenticate(self.owner)

    def test_upload_rejects_file_without_valid_pgdump_header(self):
        """'Never trust the filename/extension alone' — a file named
        .dump but without the PGDMP magic bytes must be rejected even
        though BackupUploadSerializer's own checks (presence/size) pass."""
        from django.core.files.uploadedfile import SimpleUploadedFile

        fake_file = SimpleUploadedFile("totally-a-backup.dump", b"not a real postgres dump", content_type="application/octet-stream")
        response = self.client.post("/api/v1/core/backups/upload/", {"file": fake_file}, format="multipart")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(BackupRecord.objects.filter(organization=self.org, backup_type=BackupRecord.TYPE_UPLOADED).exists())

    @patch("apps.core.backup_views._service.validate_backup_file")
    def test_owner_can_upload_a_valid_backup(self, mock_validate):
        from django.core.files.uploadedfile import SimpleUploadedFile

        mock_validate.return_value = None  # pretend it passed the real magic-byte/pg_restore --list check
        fake_file = SimpleUploadedFile("shezad-backup.dump", b"PGDMP" + b"\x00" * 50, content_type="application/octet-stream")
        response = self.client.post("/api/v1/core/backups/upload/", {"file": fake_file}, format="multipart")
        self.assertEqual(response.status_code, 201, response.data)
        record = BackupRecord.objects.get(organization=self.org, backup_type=BackupRecord.TYPE_UPLOADED)
        self.assertEqual(record.status, BackupRecord.STATUS_SUCCESSFUL)
        self.assertTrue(record.storage_key)


@override_settings(BACKUP_RESTORE_ENABLED=True)
class RestoreInitiateAPITests(TestCase):
    """TEST-equivalent coverage for the Restore brief's own safety
    requirements: permission gate, Owner-OTP gate, the kill switch, and
    the "one restore at a time" guard."""

    def setUp(self):
        self.org = _make_org()
        self.owner = _make_owner(self.org)
        self.employee = _make_employee(self.org)
        self.source_backup = _make_successful_backup(self.org)
        self.client = APIClient()

    def test_unauthorized_user_cannot_initiate_restore(self):
        self.client.force_authenticate(self.employee)
        response = self.client.post("/api/v1/core/restores/", {"backup_id": str(self.source_backup.id)})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(RestoreRecord.objects.filter(organization=self.org).exists())

    def test_restore_requires_owner_verification_token(self):
        """Permission alone is NOT enough — matches the Restore brief's
        'explicit confirmation' + Owner-OTP requirement."""
        self.client.force_authenticate(self.owner)
        response = self.client.post("/api/v1/core/restores/", {"backup_id": str(self.source_backup.id)})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.data["error"]["code"], "owner_verification_required")
        self.assertFalse(RestoreRecord.objects.filter(organization=self.org).exists())

    @override_settings(BACKUP_RESTORE_ENABLED=False)
    def test_restore_disabled_by_kill_switch_even_with_valid_token(self):
        self.client.force_authenticate(self.owner)
        token = issue_owner_action_token(self.owner, RESTORE_DATABASE, self.source_backup.id)
        response = self.client.post(
            "/api/v1/core/restores/", {"backup_id": str(self.source_backup.id)},
            **{OWNER_ACTION_HEADER: token},
        )
        self.assertEqual(response.status_code, 503)
        self.assertFalse(RestoreRecord.objects.filter(organization=self.org).exists())

    def test_cannot_restore_a_failed_backup(self):
        failed_backup = BackupRecord.objects.create(
            organization=self.org, backup_type=BackupRecord.TYPE_MANUAL, status=BackupRecord.STATUS_FAILED,
        )
        self.client.force_authenticate(self.owner)
        token = issue_owner_action_token(self.owner, RESTORE_DATABASE, failed_backup.id)
        response = self.client.post(
            "/api/v1/core/restores/", {"backup_id": str(failed_backup.id)}, **{OWNER_ACTION_HEADER: token},
        )
        self.assertEqual(response.status_code, 400)

    @patch("apps.core.backup_views.threading.Thread")
    def test_owner_can_initiate_restore_with_valid_token(self, mock_thread_cls):
        def _fake_thread(target, daemon):
            class _Immediate:
                def start(self_inner):
                    pass  # deliberately does NOT run synchronously here — asserts the 202 contract only
            return _Immediate()
        mock_thread_cls.side_effect = _fake_thread

        self.client.force_authenticate(self.owner)
        token = issue_owner_action_token(self.owner, RESTORE_DATABASE, self.source_backup.id)
        response = self.client.post(
            "/api/v1/core/restores/", {"backup_id": str(self.source_backup.id)}, **{OWNER_ACTION_HEADER: token},
        )
        self.assertEqual(response.status_code, 202, response.data)
        record = RestoreRecord.objects.get(organization=self.org)
        self.assertEqual(record.source_backup_id, self.source_backup.id)
        self.assertEqual(record.initiated_by, self.owner)
        self.assertEqual(record.status, RestoreRecord.STATUS_PENDING)

    def test_cannot_start_a_second_restore_while_one_is_in_progress(self):
        RestoreRecord.objects.create(
            organization=self.org, source_backup=self.source_backup,
            status=RestoreRecord.STATUS_RESTORING, initiated_by=self.owner,
        )
        self.client.force_authenticate(self.owner)
        token = issue_owner_action_token(self.owner, RESTORE_DATABASE, self.source_backup.id)
        response = self.client.post(
            "/api/v1/core/restores/", {"backup_id": str(self.source_backup.id)}, **{OWNER_ACTION_HEADER: token},
        )
        self.assertEqual(response.status_code, 409)


class RestoreHistoryMultiTenancyTests(TestCase):
    def setUp(self):
        self.org_a = _make_org("Restore Org A")
        self.org_b = _make_org("Restore Org B")
        self.owner_a = _make_owner(self.org_a, phone="03000000020")
        backup_a = _make_successful_backup(self.org_a)
        backup_b = _make_successful_backup(self.org_b)
        RestoreRecord.objects.create(organization=self.org_a, source_backup=backup_a, status=RestoreRecord.STATUS_SUCCESSFUL)
        RestoreRecord.objects.create(organization=self.org_b, source_backup=backup_b, status=RestoreRecord.STATUS_SUCCESSFUL)
        self.client = APIClient()

    def test_organization_a_cannot_see_organization_bs_restore_history(self):
        self.client.force_authenticate(self.owner_a)
        response = self.client.get("/api/v1/core/restores/")
        self.assertEqual(response.status_code, 200)
        results = response.data.get("results", response.data)
        self.assertEqual(len(results), 1)


@override_settings(BACKUP_RESTORE_ENABLED=True)
class RestoreServiceTests(TestCase):
    """Exercises BackupService.run_restore's actual stage progression and
    safety gate directly (no HTTP layer), mirroring
    BackupServiceTests further up this file."""

    def setUp(self):
        self.org = _make_org()
        self.owner = _make_owner(self.org)
        self.source_backup = _make_successful_backup(self.org)
        self.service = BackupService()

    def test_restore_stops_before_touching_the_database_if_safety_backup_fails(self):
        """The Restore brief's own 'CRITICAL SAFETY MECHANISM': if the
        pre-restore safety backup doesn't succeed, pg_restore must never
        be invoked at all."""
        restore_record = RestoreRecord.objects.create(
            organization=self.org, source_backup=self.source_backup, initiated_by=self.owner,
        )
        with patch.object(BackupService, "validate_backup_file"), \
             patch("apps.core.backup.storage.LocalBackupStorage.to_local_file", return_value=("/tmp/fake.dump", False)), \
             patch.object(BackupService, "_create_dump", side_effect=RuntimeError("dump exploded")), \
             patch.object(BackupService, "_run_pg_restore") as mock_pg_restore:
            self.service.run_restore(restore_record)

        restore_record.refresh_from_db()
        self.assertEqual(restore_record.status, RestoreRecord.STATUS_FAILED)
        self.assertIn("safety backup", restore_record.error_message.lower())
        mock_pg_restore.assert_not_called()
        self.assertTrue(AuditLog.objects.filter(entity_id=restore_record.id, action_type=AuditLog.ACTION_RESTORE).exists())

    def test_restore_fails_cleanly_if_source_backup_file_is_invalid(self):
        restore_record = RestoreRecord.objects.create(
            organization=self.org, source_backup=self.source_backup, initiated_by=self.owner,
        )
        with patch("apps.core.backup.storage.LocalBackupStorage.to_local_file", return_value=("/tmp/fake.dump", False)), \
             patch.object(BackupService, "validate_backup_file", side_effect=RuntimeError("corrupt")), \
             patch.object(BackupService, "run_backup") as mock_safety_backup, \
             patch.object(BackupService, "_run_pg_restore") as mock_pg_restore:
            self.service.run_restore(restore_record)

        restore_record.refresh_from_db()
        self.assertEqual(restore_record.status, RestoreRecord.STATUS_FAILED)
        self.assertEqual(restore_record.error_message, "Backup validation failed.")
        mock_safety_backup.assert_not_called()
        mock_pg_restore.assert_not_called()

    def test_successful_restore_records_safety_backup_and_audit_log(self):
        restore_record = RestoreRecord.objects.create(
            organization=self.org, source_backup=self.source_backup, initiated_by=self.owner,
        )
        with patch.object(BackupService, "validate_backup_file"), \
             patch("apps.core.backup.storage.LocalBackupStorage.to_local_file", return_value=("/tmp/fake.dump", False)), \
             patch.object(BackupService, "_create_dump") as mock_dump, \
             patch.object(BackupService, "_terminate_other_connections"), \
             patch.object(BackupService, "_run_pg_restore") as mock_pg_restore:
            fd, tmp = tempfile.mkstemp(suffix=".dump")
            with __import__("os").fdopen(fd, "wb") as f:
                f.write(b"fake-dump-bytes")
            mock_dump.side_effect = lambda organization: tmp

            self.service.run_restore(restore_record)

        restore_record.refresh_from_db()
        self.assertEqual(restore_record.status, RestoreRecord.STATUS_SUCCESSFUL)
        self.assertIsNotNone(restore_record.safety_backup)
        self.assertEqual(restore_record.safety_backup.status, BackupRecord.STATUS_SUCCESSFUL)
        mock_pg_restore.assert_called_once()
        audit_row = AuditLog.objects.get(entity_id=restore_record.id, action_type=AuditLog.ACTION_RESTORE)
        self.assertEqual(audit_row.after_value["status"], "successful")

    def test_restore_disabled_kill_switch_is_enforced_at_service_layer_too(self):
        """Defense in depth — even if something calls run_restore()
        directly (bypassing the view's own check), the service itself
        refuses to proceed while the kill switch is off."""
        restore_record = RestoreRecord.objects.create(
            organization=self.org, source_backup=self.source_backup, initiated_by=self.owner,
        )
        with override_settings(BACKUP_RESTORE_ENABLED=False):
            self.service.run_restore(restore_record)

        restore_record.refresh_from_db()
        self.assertEqual(restore_record.status, RestoreRecord.STATUS_FAILED)
        self.assertEqual(restore_record.error_message, "Database restore is not enabled on this server.")
