"""
BackupService -- the only place in the codebase that actually talks to
`pg_dump` or a storage backend for the Backup & Recovery feature.

Called from exactly two places, both server-side (never the browser, never
depending on the owner's own computer being on):

  1. apps.core.backup_views.BackupRunView (POST /backups/run/) -- runs the
     backup on a background thread so the HTTP request returns immediately
     with the new BackupRecord's id ("pending"), rather than blocking for
     however long pg_dump takes.

  2. apps.core.management.commands.run_scheduled_backups -- a cron-
     compatible management command (see that file's docstring for exactly
     how to wire it into your hosting provider's scheduler / OS cron /
     Windows Task Scheduler). This is what makes backups happen on a
     schedule without Celery/APScheduler -- no new infrastructure
     dependency for a job that only needs to run every few minutes.

Every method here takes/returns plain Django model instances and never
raises a storage/subprocess exception past its own boundary -- callers get
a BackupRecord with status="failed" and a safe, human-readable
`error_message` instead. The real exception is always logged (server-side
logs only) via the module logger.
"""
from __future__ import annotations

import logging
import os
import re
import subprocess
import tempfile
from datetime import datetime, timedelta
from datetime import timezone as dt_timezone
from zoneinfo import ZoneInfo

from django.conf import settings
from django.db import connections
from django.utils import timezone as dj_timezone

from apps.core.models import BackupRecord
from apps.core.settings_registry import get_settings_bulk

from .storage import BackupStorageError, get_backup_storage, new_backup_filename

logger = logging.getLogger(__name__)

BACKUP_SETTING_KEYS = [
    "backup.enabled",
    "backup.frequency",
    "backup.time",
    "backup.day_of_week",
    "backup.retention_days",
]

# Python's date.weekday(): Monday=0 ... Sunday=6
_WEEKDAY_INDEX = {
    "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
    "friday": 4, "saturday": 5, "sunday": 6,
}

_GENERIC_FAILURE_MESSAGE = (
    "The backup could not be completed. The system will retry according to your backup schedule."
)

# Restore & Recovery -- one safe message per stage, matching the Restore
# brief's own examples verbatim. Never replaced with the real exception
# text (see BackupService.run_restore) -- the real reason always goes to
# the server logs only.
_RESTORE_DISABLED_MESSAGE = "Database restore is not enabled on this server."
_RESTORE_VALIDATION_FAILED_MESSAGE = "Backup validation failed."
_RESTORE_SAFETY_BACKUP_FAILED_MESSAGE = "Unable to create a safety backup. Restore cancelled."
_RESTORE_FAILED_MESSAGE = "Restore failed. The previous database backup is available for recovery."


def get_backup_config(organization) -> dict:
    """Resolved {enabled, frequency, time, day_of_week, retention_days}
    for one org -- flat, unprefixed keys, unlike get_settings_bulk()'s
    normal "backup.enabled"-style keys, since every other function in
    this module and the API layer (apps.core.backup_views) work with the
    short names."""
    raw = get_settings_bulk(organization, BACKUP_SETTING_KEYS)
    return {key.split(".", 1)[1]: value for key, value in raw.items()}


def _parse_time(time_str: str) -> tuple[int, int]:
    try:
        hour_str, minute_str = str(time_str).split(":")
        hour, minute = int(hour_str), int(minute_str)
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            raise ValueError
        return hour, minute
    except (ValueError, AttributeError):
        return 2, 0  # matches the registry default of "02:00"


def _org_timezone(organization) -> ZoneInfo:
    try:
        return ZoneInfo(organization.timezone or "UTC")
    except Exception:
        return ZoneInfo("UTC")


def get_next_scheduled_run(cfg: dict, organization, now=None):
    """Next future UTC datetime the automatic backup is scheduled to run,
    or None if automatic backups are disabled. Used only for display
    ("Next Backup: ...") -- the scheduler itself (see
    get_previous_scheduled_run) works off the most recent past occurrence,
    not this one."""
    if not cfg.get("enabled"):
        return None
    tz = _org_timezone(organization)
    now = now or dj_timezone.now()
    now_local = now.astimezone(tz)
    hour, minute = _parse_time(cfg.get("time"))
    candidate = now_local.replace(hour=hour, minute=minute, second=0, microsecond=0)

    if cfg.get("frequency") == "weekly":
        target_weekday = _WEEKDAY_INDEX.get(str(cfg.get("day_of_week")).lower(), 6)
        days_ahead = (target_weekday - candidate.weekday()) % 7
        candidate += timedelta(days=days_ahead)
        if candidate <= now_local:
            candidate += timedelta(days=7)
    else:
        if candidate <= now_local:
            candidate += timedelta(days=1)

    return candidate.astimezone(dt_timezone.utc)


def get_previous_scheduled_run(cfg: dict, organization, now=None):
    """Most recent UTC datetime (at or before `now`) the automatic backup
    was due. Used by the scheduler to decide whether today's/this week's
    backup has already run -- see run_scheduled_backups.py."""
    if not cfg.get("enabled"):
        return None
    tz = _org_timezone(organization)
    now = now or dj_timezone.now()
    now_local = now.astimezone(tz)
    hour, minute = _parse_time(cfg.get("time"))
    candidate = now_local.replace(hour=hour, minute=minute, second=0, microsecond=0)

    if cfg.get("frequency") == "weekly":
        target_weekday = _WEEKDAY_INDEX.get(str(cfg.get("day_of_week")).lower(), 6)
        days_back = (candidate.weekday() - target_weekday) % 7
        candidate -= timedelta(days=days_back)
        if candidate > now_local:
            candidate -= timedelta(days=7)
    else:
        if candidate > now_local:
            candidate -= timedelta(days=1)

    return candidate.astimezone(dt_timezone.utc)


class BackupService:
    """Stateless -- every method takes the organization/record it needs."""

    def __init__(self, storage=None):
        self._storage = storage  # lazily resolved via get_backup_storage() if None

    def _resolve_storage(self):
        if self._storage is None:
            self._storage = get_backup_storage()
        return self._storage

    # -- Public API ---------------------------------------------------

    def run_backup(self, organization, *, backup_type, triggered_by=None) -> BackupRecord:
        """
        Creates a BackupRecord and runs the backup to completion
        synchronously (dump -> verify -> upload -> mark successful/failed).
        Callers that must not block (the "Backup Now" HTTP view) should
        invoke this from a background thread; the scheduler command calls
        it directly since it already runs outside the request/response
        cycle.
        """
        record = BackupRecord.objects.create(
            organization=organization,
            backup_type=backup_type,
            status=BackupRecord.STATUS_PENDING,
            triggered_by=triggered_by,
        )
        self._execute(record, organization)
        return record

    def get_backup_status(self, organization) -> dict:
        cfg = get_backup_config(organization)
        last_backup = (
            BackupRecord.objects.filter(organization=organization)
            .order_by("-created_at")
            .first()
        )
        last_successful = (
            BackupRecord.objects.filter(
                organization=organization, status=BackupRecord.STATUS_SUCCESSFUL
            )
            .order_by("-created_at")
            .first()
        )
        return {
            "last_backup": last_backup,
            "last_successful_backup": last_successful,
            "next_scheduled_at": get_next_scheduled_run(cfg, organization),
        }

    def delete_expired_backups(self, organization=None) -> int:
        """
        Removes BackupRecord rows (and their underlying storage files)
        older than the organization's configured retention_days. Only
        ever touches this app's own backup-history table and the backup
        files it owns in storage -- never live ERP data. Returns the
        number of records deleted. `organization=None` sweeps every
        organization (used by the scheduler's daily cleanup pass).
        """
        from apps.core.models import Organization  # local import avoids a circular import at module load

        storage = self._resolve_storage()
        organizations = [organization] if organization else Organization.objects.filter(is_active=True)
        deleted_count = 0

        for org in organizations:
            cfg = get_backup_config(org)
            try:
                retention_days = int(cfg.get("retention_days") or 30)
            except (TypeError, ValueError):
                retention_days = 30
            cutoff = dj_timezone.now() - timedelta(days=retention_days)

            expired = BackupRecord.objects.filter(organization=org, created_at__lt=cutoff)
            for record in expired:
                if record.storage_key:
                    try:
                        storage.delete(record.storage_key)
                    except BackupStorageError:
                        logger.exception("Failed deleting expired backup file for record %s", record.id)
                        continue  # keep the DB row if the file couldn't be confirmed deleted
                record.delete()
                deleted_count += 1

        return deleted_count

    def run_restore(self, restore_record) -> None:
        """
        Executes one restore attempt end to end, advancing
        RestoreRecord.status through pending -> validating ->
        safety_backup -> restoring -> successful/failed. Never raises
        past this method -- every failure path leaves the record
        "failed" with one of three safe, stage-specific messages (the
        exact wording the Restore brief specifies); the real exception is
        always logged server-side only via the module logger.

        The three stages, in order, and why each one can stop everything:

          1. VALIDATING -- resolves the source backup to a local file and
             checks it's actually a readable PostgreSQL custom-format
             archive (magic bytes + `pg_restore --list`, which only reads
             the archive's table of contents -- no database is touched
             yet). A corrupt/foreign file is rejected here, before
             anything about the live database changes.

          2. SAFETY_BACKUP -- creates a brand new backup of the CURRENT
             database (reusing run_backup() -- the exact same mechanism
             as an ordinary "Backup Now", not a second implementation)
             and requires it to come back "successful" before proceeding
             one step further. This is the Restore brief's own "CRITICAL
             SAFETY MECHANISM": if this fails for any reason, the restore
             stops here, untouched, full stop.

          3. RESTORING -- only reached once both of the above succeeded.
             Terminates other Postgres connections to this database
             (best-effort -- reduces lock contention from Django's own
             web-worker connections) and runs `pg_restore --clean
             --if-exists --schema=<BACKUP_DATABASE_SCHEMA>` against the
             validated file. Scoped to the same one schema as backups
             (see _create_dump's docstring) so Supabase's own managed
             schemas (auth/storage/realtime/...) are never touched.
        """
        if not getattr(settings, "BACKUP_RESTORE_ENABLED", False):
            self._fail_restore(restore_record, _RESTORE_DISABLED_MESSAGE)
            return

        organization = restore_record.organization
        source_backup = restore_record.source_backup

        restore_record.status = restore_record.STATUS_VALIDATING
        restore_record.started_at = dj_timezone.now()
        restore_record.save(update_fields=["status", "started_at", "updated_at"])

        local_path = None
        is_temp = False
        try:
            storage = self._resolve_storage()
            local_path, is_temp = storage.to_local_file(source_backup.storage_key)
            self.validate_backup_file(local_path)
        except Exception:
            logger.exception(
                "Restore validation failed for restore %s (source backup %s)",
                restore_record.id, source_backup.id,
            )
            self._cleanup_temp_file(local_path, is_temp)
            self._fail_restore(restore_record, _RESTORE_VALIDATION_FAILED_MESSAGE)
            return

        try:
            restore_record.status = restore_record.STATUS_SAFETY_BACKUP
            restore_record.save(update_fields=["status", "updated_at"])
            safety_backup = self.run_backup(
                organization, backup_type=BackupRecord.TYPE_MANUAL, triggered_by=restore_record.initiated_by,
            )
            if safety_backup.status != BackupRecord.STATUS_SUCCESSFUL:
                self._cleanup_temp_file(local_path, is_temp)
                self._fail_restore(restore_record, _RESTORE_SAFETY_BACKUP_FAILED_MESSAGE)
                return
            restore_record.safety_backup = safety_backup
            restore_record.save(update_fields=["safety_backup", "updated_at"])
        except Exception:
            logger.exception("Safety backup failed before restore %s", restore_record.id)
            self._cleanup_temp_file(local_path, is_temp)
            self._fail_restore(restore_record, _RESTORE_SAFETY_BACKUP_FAILED_MESSAGE)
            return

        try:
            restore_record.status = restore_record.STATUS_RESTORING
            restore_record.save(update_fields=["status", "updated_at"])
            self._terminate_other_connections()
            self._run_pg_restore(local_path)
        except Exception:
            logger.exception("Restore failed for restore %s", restore_record.id)
            self._fail_restore(restore_record, _RESTORE_FAILED_MESSAGE)
            return
        finally:
            self._cleanup_temp_file(local_path, is_temp)

        restore_record.status = restore_record.STATUS_SUCCESSFUL
        restore_record.completed_at = dj_timezone.now()
        restore_record.save(update_fields=["status", "completed_at", "updated_at"])
        self._write_restore_audit_log(restore_record)

    def _write_restore_audit_log(self, restore_record) -> None:
        """
        A database restore is a critical administrative action -- record
        one AuditLog row per attempt (success or failure), reusing the
        existing system-wide audit trail (apps.core.models.AuditLog)
        rather than a separate logging mechanism. Never includes
        passwords/tokens/connection strings -- after_value only ever
        holds record ids, status, duration, and the same safe
        error_message already shown to the Owner.
        """
        from apps.core.models import AuditLog

        actor = restore_record.initiated_by
        if actor is None:
            # Should never happen in practice -- RestoreRunView always
            # sets initiated_by to the authenticated requester -- but
            # AuditLog.actor is required (on_delete=PROTECT), so this is
            # a defensive skip rather than a hard crash of the restore
            # itself over a logging concern.
            logger.warning("Skipping audit log for restore %s -- no initiated_by user recorded", restore_record.id)
            return

        AuditLog.objects.create(
            organization=restore_record.organization,
            actor=actor,
            action_type=AuditLog.ACTION_RESTORE,
            entity_table="restore_records",
            entity_id=restore_record.id,
            after_value={
                "restore_id": str(restore_record.id),
                "source_backup_id": str(restore_record.source_backup_id),
                "safety_backup_id": str(restore_record.safety_backup_id) if restore_record.safety_backup_id else None,
                "status": restore_record.status,
                "duration_seconds": restore_record.duration_seconds,
                "error_message": restore_record.error_message,
            },
        )

    def validate_backup_file(self, local_path: str) -> None:
        """
        Fast, non-destructive validation -- never connects to any
        database. Two checks, both required before a file is ever
        eligible for restore:

          1. Magic-byte check (`PGDMP`) -- the brief's own "never trust
             the filename/extension alone" requirement. An uploaded
             backup (BackupUploadView) already runs this same check at
             upload time; this second check at restore time protects
             against a file that changed on disk between upload and
             restore, or one that came from an older BackupRecord.

          2. `pg_restore --list` -- parses the archive's table of
             contents to confirm it's a structurally intact custom-format
             dump (catches truncated/corrupted files). Reads the file
             only; does not require or use any database connection.
        """
        if not os.path.isfile(local_path) or os.path.getsize(local_path) <= 0:
            raise RuntimeError("Backup file is missing or empty.")

        with open(local_path, "rb") as fh:
            header = fh.read(5)
        if header != b"PGDMP":
            raise RuntimeError("This does not look like a PostgreSQL custom-format backup.")

        pg_restore_path = getattr(settings, "PG_RESTORE_PATH", "pg_restore") or "pg_restore"
        try:
            result = subprocess.run(
                [pg_restore_path, "--list", local_path], capture_output=True, timeout=60, check=False,
            )
        except FileNotFoundError as exc:
            raise RuntimeError(
                "pg_restore was not found on this server. Install the PostgreSQL client tools."
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("Backup validation timed out.") from exc

        if result.returncode != 0:
            logger.error(
                "pg_restore --list failed for %s: %s",
                local_path, result.stderr.decode(errors="replace")[:4000],
            )
            raise RuntimeError("This backup file appears to be corrupt or unsupported.")

    # -- Internal ------------------------------------------------------

    def _execute(self, record: BackupRecord, organization):
        record.status = BackupRecord.STATUS_RUNNING
        record.started_at = dj_timezone.now()
        record.save(update_fields=["status", "started_at", "updated_at"])

        tmp_path = None
        try:
            tmp_path = self._create_dump(organization)
            self._verify_dump(tmp_path)
            filename = new_backup_filename()
            stored = self._resolve_storage().save(
                organization_id=organization.id, local_file_path=tmp_path, filename=filename
            )
            tmp_path = None  # storage.save() takes ownership (moves/uploads-then-deletes) the temp file

            record.status = BackupRecord.STATUS_SUCCESSFUL
            record.storage_key = stored.storage_key
            record.file_size_bytes = stored.file_size_bytes
            record.completed_at = dj_timezone.now()
            record.save(update_fields=[
                "status", "storage_key", "file_size_bytes", "completed_at", "updated_at",
            ])
        except Exception:
            logger.exception("Backup failed for organization %s (record %s)", organization.id, record.id)
            record.status = BackupRecord.STATUS_FAILED
            record.completed_at = dj_timezone.now()
            record.error_message = _GENERIC_FAILURE_MESSAGE
            record.save(update_fields=["status", "completed_at", "error_message", "updated_at"])
        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

    def _create_dump(self, organization) -> str:
        """
        Shells out to pg_dump for the ERP's PostgreSQL/Supabase database,
        producing a compressed, custom-format dump (`pg_restore`-
        compatible) at a private temp path. Credentials come from Django's
        own DATABASES["default"] connection settings (config/settings.py,
        itself sourced from environment variables) -- never duplicated or
        re-entered anywhere in the Backup & Recovery UI/API.

        Scoped to settings.BACKUP_DATABASE_SCHEMA ("public" by default)
        rather than the whole database -- on Supabase specifically, the
        same physical database also holds Supabase-managed schemas
        (auth, storage, realtime, ...) that this ERP has no business
        backing up or, more importantly, ever restoring over. See
        apps.core.backup.service.BackupService.run_restore, which applies
        the same scoping on the way back in.
        """
        db = connections["default"].settings_dict
        fd, tmp_path = tempfile.mkstemp(prefix="shezad-backup-", suffix=".dump")
        os.close(fd)

        command = [
            getattr(settings, "PG_DUMP_PATH", "pg_dump") or "pg_dump",
            "--format=custom",
            "--no-owner",
            "--no-privileges",
            f"--schema={getattr(settings, 'BACKUP_DATABASE_SCHEMA', 'public')}",
            f"--file={tmp_path}",
            f"--host={db.get('HOST') or 'localhost'}",
            f"--port={db.get('PORT') or '5432'}",
            f"--username={db.get('USER') or 'postgres'}",
            db.get("NAME") or "",
        ]
        env = dict(os.environ)
        if db.get("PASSWORD"):
            env["PGPASSWORD"] = db["PASSWORD"]

        try:
            result = subprocess.run(
                command, env=env, capture_output=True, timeout=60 * 30, check=False,
            )
        except FileNotFoundError as exc:
            raise RuntimeError(
                "pg_dump was not found on this server. Install the PostgreSQL client tools "
                "(matching your server's PostgreSQL version) or set PG_DUMP_PATH."
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("Database backup timed out.") from exc

        if result.returncode != 0:
            # stderr can legitimately mention the DB name/host but pg_dump
            # never echoes the password back -- still, only the *safe*
            # generic message ever reaches BackupRecord.error_message; the
            # real stderr goes to server logs only, for a developer to
            # investigate.
            logger.error(
                "pg_dump failed (exit %s) for org backup: %s",
                result.returncode,
                result.stderr.decode(errors="replace")[:4000],
            )
            raise RuntimeError("pg_dump exited with a non-zero status.")

        return tmp_path

    def _verify_dump(self, path: str) -> None:
        if not os.path.isfile(path) or os.path.getsize(path) <= 0:
            raise RuntimeError("Backup file was not created or is empty.")

    def _fail_restore(self, restore_record, message: str) -> None:
        restore_record.status = restore_record.STATUS_FAILED
        restore_record.completed_at = dj_timezone.now()
        restore_record.error_message = message
        restore_record.save(update_fields=["status", "completed_at", "error_message", "updated_at"])
        self._write_restore_audit_log(restore_record)

    def _cleanup_temp_file(self, path, is_temp) -> None:
        if is_temp and path and os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                pass

    def _terminate_other_connections(self) -> None:
        """
        Best-effort: terminates every OTHER Postgres backend connected to
        this same database (Django's own web-worker connections, any
        other open session) right before a restore, to reduce lock
        contention against the `--clean` DROP statements pg_restore is
        about to issue. Never touches connections to any OTHER database
        on the server -- Supabase's own services that live in separate
        databases (if any) are unaffected; those living in the SAME
        database under a different schema (auth/storage/realtime) WILL
        be disconnected here and will simply reconnect afterwards, same
        as any other client -- this is an expected, temporary disruption
        during a restore, not a bug.

        Requires the connecting role to have privileges to terminate
        other backends (superuser, or membership in pg_signal_backend, or
        being the same role as the target backend) -- Supabase's default
        service-role/postgres connection normally satisfies this. If it
        doesn't, this step silently does nothing (logged, not raised) --
        pg_restore may then hit lock timeouts of its own, which still
        surfaces as an ordinary restore failure rather than a crash here.
        """
        from django.db import connection as django_connection

        db_name = connections["default"].settings_dict.get("NAME")
        try:
            with django_connection.cursor() as cursor:
                cursor.execute(
                    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                    "WHERE datname = %s AND pid <> pg_backend_pid()",
                    [db_name],
                )
        except Exception:
            logger.exception("Could not terminate other database connections before restore (continuing anyway)")
        finally:
            # Whatever state this connection is now in, don't reuse it --
            # let the next thing that needs the ORM open a fresh one.
            django_connection.close()

    # Tables this restore operation must NEVER revert, even though they
    # live in the same schema as everything else -- restoring them would
    # erase the very row tracking this restore attempt (and the safety
    # backup's row, frozen mid-write at dump time), and would violate
    # AuditLog's own immutability guarantee (see AuditLog.delete()/save()
    # in apps/core/models.py -- audit rows must never be reverted/erased
    # by anything, including this feature's own operation). Confirmed via
    # a real local-Postgres dry run during development: without this
    # exclusion list, a restore silently wiped its own RestoreRecord row
    # mid-operation and crashed. Still fully captured by every backup
    # (this list is restore-only, not passed to _create_dump) -- so a
    # backup remains a complete, accurate snapshot; only the *restore*
    # step protects its own bookkeeping.
    _RESTORE_EXCLUDED_TABLES = ("backup_records", "restore_records", "audit_logs")

    def _build_filtered_restore_list(self, dump_path: str) -> str:
        """
        Unlike pg_dump, pg_restore has no `--exclude-table` flag -- the
        documented technique is: `--list` to get the archive's table of
        contents, drop the lines belonging to the tables to protect, then
        feed the filtered list back in via `--use-list`. Returns the path
        to a temp file holding the filtered TOC; the caller
        (_run_pg_restore) is responsible for deleting it.

        Matches each excluded table name as a whole word, which also
        catches its constraints/indexes/etc in the TOC (Django's default
        naming convention prefixes those with the table name, e.g.
        "backup_records_pkey") without needing to enumerate every
        associated object individually.
        """
        pg_restore_path = getattr(settings, "PG_RESTORE_PATH", "pg_restore") or "pg_restore"
        result = subprocess.run(
            [pg_restore_path, "--list", dump_path], capture_output=True, timeout=60, check=False,
        )
        if result.returncode != 0:
            raise RuntimeError("Could not read the backup archive's table of contents.")

        excluded_patterns = [
            re.compile(rf"\b{re.escape(name)}\b") for name in self._RESTORE_EXCLUDED_TABLES
        ]
        kept_lines = []
        for line in result.stdout.decode(errors="replace").splitlines():
            if line.strip().startswith(";") or not line.strip():
                kept_lines.append(line)  # header/comment/blank line -- always keep
                continue
            if any(pattern.search(line) for pattern in excluded_patterns):
                continue
            kept_lines.append(line)

        fd, list_path = tempfile.mkstemp(prefix="shezad-restore-list-", suffix=".txt")
        with os.fdopen(fd, "w") as fh:
            fh.write("\n".join(kept_lines))
        return list_path

    def _run_pg_restore(self, dump_path: str) -> None:
        """
        Shells out to pg_restore against the ERP's PostgreSQL/Supabase
        database. `--clean --if-exists` drops existing objects before
        recreating them (a true point-in-time restore, not a merge);
        `--schema=<BACKUP_DATABASE_SCHEMA>` scopes both the drop and the
        recreate to that one schema only -- see _create_dump's docstring
        for why this matters specifically on Supabase.

        Any non-zero pg_restore exit code is treated as failure, even
        though pg_restore can sometimes exit non-zero on minor warnings
        unrelated to data integrity (e.g. a harmless ownership/grant
        notice) -- `--no-owner --no-privileges` already eliminates most
        of those, and treating everything else as failure is the
        conservative, correct default for a database restore: silently
        accepting a restore that had ANY reported error is far worse
        than a false-alarm "failed" that a developer checks in the
        server logs (which hold the real pg_restore stderr) and finds
        was actually fine.
        """
        db = connections["default"].settings_dict
        pg_restore_path = getattr(settings, "PG_RESTORE_PATH", "pg_restore") or "pg_restore"
        schema = getattr(settings, "BACKUP_DATABASE_SCHEMA", "public")

        list_path = self._build_filtered_restore_list(dump_path)
        try:
            command = [
                pg_restore_path,
                "--clean",
                "--if-exists",
                "--no-owner",
                "--no-privileges",
                f"--schema={schema}",
                f"--use-list={list_path}",
                f"--host={db.get('HOST') or 'localhost'}",
                f"--port={db.get('PORT') or '5432'}",
                f"--username={db.get('USER') or 'postgres'}",
                f"--dbname={db.get('NAME') or 'postgres'}",
                dump_path,
            ]
            env = dict(os.environ)
            if db.get("PASSWORD"):
                env["PGPASSWORD"] = db["PASSWORD"]

            try:
                result = subprocess.run(
                    command, env=env, capture_output=True, timeout=60 * 30, check=False,
                )
            except FileNotFoundError as exc:
                raise RuntimeError(
                    "pg_restore was not found on this server. Install the PostgreSQL client tools."
                ) from exc
            except subprocess.TimeoutExpired as exc:
                raise RuntimeError("Restore timed out.") from exc

            if result.returncode != 0:
                logger.error(
                    "pg_restore failed (exit %s): %s",
                    result.returncode, result.stderr.decode(errors="replace")[:4000],
                )
                raise RuntimeError("pg_restore exited with a non-zero status.")
        finally:
            if os.path.exists(list_path):
                try:
                    os.remove(list_path)
                except OSError:
                    pass
