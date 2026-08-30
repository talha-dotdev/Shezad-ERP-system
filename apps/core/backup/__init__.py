"""
Owner-facing Database Backup & Recovery subsystem.

Package layout:
  - storage.py  -- pluggable storage backends (local disk for dev, S3/
                    S3-compatible object storage for production). Reads
                    credentials only from environment variables (see
                    config/settings.py); never accepts them from a request.
  - service.py  -- BackupService: the only place that actually shells out
                    to pg_dump, writes apps.core.models.BackupRecord rows,
                    and enforces retention. Used by both the "Backup Now"
                    API view (apps/core/backup_views.py) and the
                    server-side scheduler (apps/core/management/commands/
                    run_scheduled_backups.py) -- neither the browser nor
                    the owner's own computer ever performs the backup
                    itself, only triggers/configures it.
"""
