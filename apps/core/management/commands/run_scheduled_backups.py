"""
Server-side scheduler for automatic Backup & Recovery.

This project has no Celery/Celery Beat/Django-Q/APScheduler installed, and
adding one of those just to run a job every few minutes would be a much
bigger infrastructure change than this feature needs. Instead, this is a
plain, idempotent Django management command meant to be invoked
periodically by whatever cron-equivalent your deployment already has --
exactly the "cron-compatible management commands" option called out in
the Backup & Recovery brief.

HOW TO SCHEDULE IT (pick whichever matches your hosting):

  Linux/most VPS/hosting providers (real cron), run every 5-15 minutes:
      */10 * * * *  cd /path/to/project && /path/to/venv/bin/python manage.py run_scheduled_backups >> /var/log/shezad-backups.log 2>&1

  Windows Server (Task Scheduler):
      Create a Basic Task -> Trigger: "Daily", repeat every 10 minutes for
      a duration of 1 day -> Action: start a program ->
        Program: C:\\path\\to\\venv\\Scripts\\python.exe
        Arguments: manage.py run_scheduled_backups
        Start in: C:\\path\\to\\project

  Render / Railway / Fly.io / most PaaS: use their "Cron Job" / "Scheduled
  Job" feature to run `python manage.py run_scheduled_backups` on the same
  interval.

This command deliberately does NOT run inside a request/response cycle,
does NOT depend on the React frontend being open, and does NOT depend on
the owner's own computer being turned on -- it only needs the server
itself (wherever it's hosted) to have this one line of cron configured
once.

WHY THIS IS SAFE TO RUN EVERY FEW MINUTES:
For each active organization with automatic backups enabled, it computes
the most recent scheduled occurrence (see
apps.core.backup.service.get_previous_scheduled_run) and checks whether an
automatic BackupRecord already exists for that occurrence. If one does,
it skips the organization -- so running this command every 10 minutes (or
every minute, or twice) never produces duplicate backups for the same
scheduled slot, and a missed run (server down at the scheduled time) is
picked up automatically the next time the command executes.

Also runs the retention cleanup pass (deletes backup files/history older
than each organization's configured retention -- never touches live ERP
data) once per invocation.
"""
from django.core.management.base import BaseCommand

from apps.core.backup.service import BackupService, get_backup_config, get_previous_scheduled_run
from apps.core.models import BackupRecord, Organization


class Command(BaseCommand):
    help = "Runs any automatic database backups that are currently due, and cleans up expired backup history."

    def add_arguments(self, parser):
        parser.add_argument(
            "--organization",
            dest="organization_id",
            default=None,
            help="Only consider this organization id (by default, all active organizations are checked).",
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help="Run a backup for the selected organization(s) immediately, ignoring the schedule "
                 "and the 'already ran for this occurrence' check. Useful for testing.",
        )
        parser.add_argument(
            "--skip-retention",
            action="store_true",
            help="Skip the expired-backup cleanup pass for this invocation.",
        )

    def handle(self, *args, **options):
        service = BackupService()

        organizations = Organization.objects.filter(is_active=True)
        if options["organization_id"]:
            organizations = organizations.filter(pk=options["organization_id"])

        due_count = 0
        for organization in organizations:
            cfg = get_backup_config(organization)

            if options["force"]:
                self.stdout.write(f"Forcing backup for organization {organization.id} ({organization.name})...")
                record = service.run_backup(organization, backup_type=BackupRecord.TYPE_AUTOMATIC)
                self._report(record)
                due_count += 1
                continue

            if not cfg.get("enabled"):
                continue

            previous_run = get_previous_scheduled_run(cfg, organization)
            if previous_run is None:
                continue

            already_ran = BackupRecord.objects.filter(
                organization=organization,
                backup_type=BackupRecord.TYPE_AUTOMATIC,
                created_at__gte=previous_run,
            ).exists()
            if already_ran:
                continue

            self.stdout.write(
                f"Running scheduled backup for organization {organization.id} ({organization.name}), "
                f"due at {previous_run.isoformat()}..."
            )
            record = service.run_backup(organization, backup_type=BackupRecord.TYPE_AUTOMATIC)
            self._report(record)
            due_count += 1

        if due_count == 0:
            self.stdout.write("No organizations had a backup due.")

        if not options["skip_retention"]:
            deleted = service.delete_expired_backups(
                organizations.first() if options["organization_id"] else None
            )
            if deleted:
                self.stdout.write(f"Retention cleanup removed {deleted} expired backup record(s).")

    def _report(self, record: BackupRecord):
        if record.status == BackupRecord.STATUS_SUCCESSFUL:
            self.stdout.write(self.style.SUCCESS(
                f"  -> successful ({record.file_size_bytes} bytes, {record.duration_seconds:.1f}s)"
            ))
        else:
            self.stdout.write(self.style.ERROR(f"  -> failed: {record.error_message}"))
