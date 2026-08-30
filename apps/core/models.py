import uuid

from django.conf import settings
from django.db import models


# ---------------------------------------------------------------------------
# Abstract base models
#
# These implement the architectural principles from the Database Architecture
# document (Section 0 and Section 1 — naming conventions, UUID primary keys,
# soft delete instead of hard delete, org-scoping on every table).
# Every model in every app should inherit from these instead of re-declaring
# id/timestamps/organization on each model.
# ---------------------------------------------------------------------------


class UUIDModel(models.Model):
    """
    Base model using a UUID primary key instead of an auto-increment integer.

    Rationale (Database Architecture, Section 1): safe distributed uniqueness
    across future offline/mobile clients and multi-tenant merges, without ID
    collisions.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class TimeStampedModel(models.Model):
    """created_at / updated_at on every table, per naming conventions."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class SoftDeleteModel(models.Model):
    """
    is_deleted / deleted_at / deleted_by — used for records that are
    deactivated rather than removed. Financial/transactional tables should
    generally prefer an explicit `is_active`/`status` field instead (see the
    Database Architecture document), but this mixin is available for any
    table that needs the generic soft-delete pattern.
    """

    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    deleted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    class Meta:
        abstract = True

    def soft_delete(self, user=None):
        from django.utils import timezone

        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.deleted_by = user
        self.save(update_fields=["is_deleted", "deleted_at", "deleted_by"])


class OrganizationScopedModel(models.Model):
    """
    Every table in the schema carries an organization_id (Database
    Architecture, Section 0, Principle 3 — multi-tenancy groundwork).
    Concrete models should inherit this alongside UUIDModel/TimeStampedModel.
    """

    organization = models.ForeignKey(
        "core.Organization",
        on_delete=models.PROTECT,
        related_name="%(app_label)s_%(class)s_set",
    )

    class Meta:
        abstract = True


# ---------------------------------------------------------------------------
# Concrete models
# ---------------------------------------------------------------------------


class Organization(UUIDModel, TimeStampedModel):
    """
    Root multi-tenant boundary (Database Architecture, Section 3.1).
    V1 has exactly one row (Shezad Iron Scrap Dealer).
    """

    name = models.CharField(max_length=255)
    business_type = models.CharField(max_length=100, default="Scrap & Recycling Dealer")
    default_currency = models.CharField(max_length=3, default="PKR")
    timezone = models.CharField(max_length=50, default="Asia/Karachi")
    is_active = models.BooleanField(default=True)
    # Reports module letterhead (module brief: printed/exported reports and
    # statements need a company header). Optional — a report/statement's
    # printed header simply omits a blank line rather than showing a
    # placeholder, so this is safe to leave unset.
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    email = models.EmailField(blank=True)
    # Settings module (Company Profile): optional company logo, used on
    # Reports/PDF/Excel letterheads and printed receipts/statements
    # wherever apps.reports.exporters._company_lines()'s consumers render
    # one. Blank/None is safe everywhere that already reads it — those
    # call sites already handle a missing logo by simply not drawing one.
    logo = models.ImageField(upload_to="organization_logos/", blank=True, null=True)

    class Meta:
        db_table = "organizations"
        verbose_name = "Organization"
        verbose_name_plural = "Organizations"

    def __str__(self):
        return self.name


class Warehouse(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Physical stock location (Database Architecture, Section 3.2).
    V1 uses exactly one row per organization (`is_main=True`); V1.x
    activates additional warehouses with no schema change required.
    """

    name = models.CharField(max_length=255)
    address = models.TextField(blank=True)
    is_main = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "warehouses"
        verbose_name = "Warehouse"
        verbose_name_plural = "Warehouses"
        constraints = [
            # Exactly one "main" warehouse per organization.
            models.UniqueConstraint(
                fields=["organization"],
                condition=models.Q(is_main=True),
                name="uniq_main_warehouse_per_org",
            )
        ]

    def __str__(self):
        return f"{self.name} ({self.organization.name})"


class SystemSetting(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Organization-scoped typed key/value configuration (Database
    Architecture, Section 9.8) — e.g. low-stock default threshold,
    large-balance alert threshold, invoice numbering prefix.
    """

    key = models.CharField(max_length=100)
    value = models.JSONField()

    class Meta:
        db_table = "settings"
        verbose_name = "Setting"
        verbose_name_plural = "Settings"
        constraints = [
            models.UniqueConstraint(
                fields=["organization", "key"], name="uniq_setting_key_per_org"
            )
        ]

    def __str__(self):
        return f"{self.organization.name}:{self.key}"


class AuditLog(UUIDModel):
    """
    Immutable, system-wide activity trail (Database Architecture,
    Section 3.5). No UPDATE/DELETE should ever be permitted on this table
    at the database privilege level, including for superusers — enforce
    this with a dedicated, restricted DB role/GRANTs at deployment time;
    this model intentionally exposes no update-friendly helper methods.
    """

    ACTION_CREATE = "CREATE"
    ACTION_UPDATE = "UPDATE"
    ACTION_CANCEL = "CANCEL"
    ACTION_ADJUST = "ADJUST"
    # Restore & Recovery -- a database restore is a critical
    # administrative action, not a normal business-entity edit, but reuses
    # this same audit trail rather than a second logging mechanism. See
    # RestoreRecord/BackupService.run_restore() -- one row is written here
    # per restore attempt (success or failure), entity_table="database",
    # entity_id=<RestoreRecord.id>.
    ACTION_RESTORE = "RESTORE"
    ACTION_CHOICES = [
        (ACTION_CREATE, "Create"),
        (ACTION_UPDATE, "Update"),
        (ACTION_CANCEL, "Cancel"),
        (ACTION_ADJUST, "Adjust"),
        (ACTION_RESTORE, "Restore"),
    ]

    organization = models.ForeignKey(
        "core.Organization", on_delete=models.PROTECT, related_name="audit_logs",
        # db_constraint=False: audit rows must survive independently of
        # the organization/user rows they describe -- this matters
        # specifically for Restore & Recovery (see BackupRecord/
        # RestoreRecord below): a database restore's `pg_restore --clean`
        # necessarily drops and recreates Organization/User (they're
        # ordinary app tables, reverted like everything else), but
        # AuditLog rows must NOT be reverted along with them -- doing so
        # would silently erase audit history and violates this model's
        # own immutability guarantee (see save()/delete() below). Without
        # db_constraint=False, Postgres refuses to drop
        # organizations/users at all while a real FK constraint from
        # audit_logs still references them ("cannot drop table because
        # other objects depend on it") -- confirmed by an actual restore
        # attempt failing with exactly that error during development.
        # This is an application-level relationship only from here on;
        # Django's ORM (joins, .organization access, etc.) is unaffected
        # -- only the database-level constraint is removed.
        db_constraint=False,
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="audit_logs",
        db_constraint=False,  # see organization= above for why
    )
    action_type = models.CharField(max_length=10, choices=ACTION_CHOICES)
    entity_table = models.CharField(max_length=100)
    entity_id = models.UUIDField()
    before_value = models.JSONField(null=True, blank=True)
    after_value = models.JSONField()
    reason = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "audit_logs"
        verbose_name = "Audit Log"
        verbose_name_plural = "Audit Logs"
        indexes = [
            models.Index(fields=["organization", "entity_table", "entity_id"]),
            models.Index(fields=["actor", "created_at"]),
        ]

    def __str__(self):
        return f"{self.action_type} {self.entity_table}:{self.entity_id}"

    def save(self, *args, **kwargs):
        # Audit rows are append-only: block updates at the ORM layer as a
        # first line of defense (the authoritative enforcement is the DB
        # privilege restriction noted in the class docstring).
        if self.pk and AuditLog.objects.filter(pk=self.pk).exists():
            raise ValueError("AuditLog rows are immutable and cannot be updated.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("AuditLog rows cannot be deleted.")


class BackupRecord(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Owner-facing Backup & Recovery (Settings -> Backup & Recovery): one row
    per database backup attempt, scheduled or manual.

    The backup *policy* (enabled/frequency/time/day_of_week/retention_days)
    deliberately does NOT get its own model -- it lives in the existing
    org-scoped SystemSetting mechanism under the "backup.*" keys registered
    in apps.core.settings_registry, exactly like every other module's
    settings (numbering prefixes, default payment methods, etc.). A
    dedicated model is warranted here only for *history* -- a growing,
    append-mostly log of attempts -- which SystemSetting's one-row-per-key
    design isn't suited for.

    Created as "pending"/"running" the instant a backup starts (scheduled
    or "Backup Now"), then updated in place to "successful"/"failed" by
    apps.core.backup.service.BackupService. Rows are only ever removed by
    the retention cleanup job (BackupService.delete_expired_backups), and
    only after the underlying storage file has also been deleted -- this
    table never describes or touches live ERP data, only backup artifacts.
    """

    STATUS_PENDING = "pending"
    STATUS_RUNNING = "running"
    STATUS_SUCCESSFUL = "successful"
    STATUS_FAILED = "failed"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_RUNNING, "Running"),
        (STATUS_SUCCESSFUL, "Successful"),
        (STATUS_FAILED, "Failed"),
    ]

    TYPE_AUTOMATIC = "automatic"
    TYPE_MANUAL = "manual"
    # An Owner-supplied external .dump file (Restore -> "Upload a backup"),
    # never generated by BackupService itself -- see BackupUploadView.
    # Folded into this same history/table rather than a second parallel
    # backup concept, per the Restore brief ("do not create a second
    # unrelated backup architecture").
    TYPE_UPLOADED = "uploaded"
    TYPE_CHOICES = [
        (TYPE_AUTOMATIC, "Automatic"),
        (TYPE_MANUAL, "Manual"),
        (TYPE_UPLOADED, "Uploaded"),
    ]

    # Overrides OrganizationScopedModel's organization= (same field,
    # db_constraint=False added) -- see AuditLog.organization's comment
    # above for the full reasoning: this table must survive a `pg_restore
    # --clean` of the Organization table it references, which Postgres
    # otherwise refuses ("cannot drop table because other objects depend
    # on it") when a real FK constraint exists.
    #
    # related_name is spelled out explicitly (rather than the abstract
    # base's "%(app_label)s_%(class)s_set" template) because that
    # %(class)s substitution only happens for fields inherited from an
    # abstract base -- redeclaring the field directly on this concrete
    # model needs the literal, already-expanded value to match what the
    # abstract base would have produced ("core_backuprecord_set"), so
    # nothing else in the codebase that might reference it breaks.
    organization = models.ForeignKey(
        "core.Organization", on_delete=models.PROTECT,
        related_name="core_backuprecord_set", db_constraint=False,
    )

    backup_type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    # Opaque locator for the storage backend that holds the actual dump
    # file (a local filesystem path in dev, an object-storage key in
    # production). Never exposed to the frontend directly -- downloads
    # always go through BackupRecordViewSet.download(), which resolves
    # this via the configured storage backend (a signed/temporary URL for
    # object storage, a permission-checked streamed file response for
    # local storage). A user can never guess another organization's
    # storage_key and use it directly -- every download request is
    # re-checked against BackupRecord.organization first.
    storage_key = models.CharField(max_length=500, blank=True)
    file_size_bytes = models.BigIntegerField(null=True, blank=True)
    # Who clicked "Backup Now" -- null for automatic/scheduled runs.
    triggered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        db_constraint=False,  # see AuditLog.organization's comment above for why
    )
    # Safe, human-readable failure reason only. NEVER a raw exception
    # string/stack trace/DB DSN/credential -- see
    # apps.core.backup.service.BackupService, the only place this field is
    # ever written.
    error_message = models.TextField(blank=True)

    class Meta:
        db_table = "backup_records"
        verbose_name = "Backup Record"
        verbose_name_plural = "Backup Records"
        indexes = [
            models.Index(fields=["organization", "-created_at"]),
            models.Index(fields=["organization", "status"]),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.backup_type}:{self.status}:{self.id}"

    @property
    def duration_seconds(self):
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None


class RestoreRecord(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Owner-facing Backup & Recovery -> Restore: one row per restore attempt.

    Mirrors BackupRecord's shape deliberately (status/type-of-progression
    tracking, org-scoped, safe error message only) rather than inventing a
    different tracking convention, but is its own model because a restore
    describes a fundamentally different operation -- it reads an existing
    BackupRecord as its *input* (source_backup) and, as a precondition,
    creates a brand new BackupRecord as a safety net (safety_backup)
    before ever touching the live database. See
    apps.core.backup.service.BackupService.run_restore for the only place
    that writes to this table.
    """

    STATUS_PENDING = "pending"
    STATUS_VALIDATING = "validating"
    STATUS_SAFETY_BACKUP = "safety_backup"
    STATUS_RESTORING = "restoring"
    STATUS_SUCCESSFUL = "successful"
    STATUS_FAILED = "failed"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_VALIDATING, "Validating"),
        (STATUS_SAFETY_BACKUP, "Creating Safety Backup"),
        (STATUS_RESTORING, "Restoring"),
        (STATUS_SUCCESSFUL, "Successful"),
        (STATUS_FAILED, "Failed"),
    ]

    # Overrides OrganizationScopedModel's organization= -- same
    # db_constraint=False reasoning as BackupRecord.organization above
    # (this table must survive a `pg_restore --clean` of the Organization
    # table it references).
    organization = models.ForeignKey(
        "core.Organization", on_delete=models.PROTECT,
        related_name="core_restorerecord_set", db_constraint=False,
    )

    # The backup being restored FROM -- may be automatic/manual/uploaded
    # (BackupRecord.TYPE_CHOICES), restore doesn't care which. PROTECT:a
    # backup that has ever been used as a restore source must never be
    # silently deleted out from under this history row (retention cleanup
    # -- BackupService.delete_expired_backups -- already only ever
    # touches records past their retention window, but this is a second,
    # explicit guarantee at the schema level).
    source_backup = models.ForeignKey(
        "core.BackupRecord", on_delete=models.PROTECT, related_name="restores_from",
    )
    # The fresh, verified-successful backup of the CURRENT database taken
    # automatically right before this restore began (see the Restore
    # brief's "CRITICAL SAFETY MECHANISM"). Null only while status is
    # still "pending"/"validating" (i.e. we haven't gotten there yet) or
    # if the restore failed before a safety backup could even be
    # attempted (e.g. source validation itself failed).
    safety_backup = models.ForeignKey(
        "core.BackupRecord",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="restores_safety_for",
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    initiated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
        db_constraint=False,  # see AuditLog.organization's comment for why
    )
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    # Safe, human-readable failure reason only -- same rule as
    # BackupRecord.error_message (see BackupService.run_restore, the only
    # writer of this field).
    error_message = models.TextField(blank=True)

    class Meta:
        db_table = "restore_records"
        verbose_name = "Restore Record"
        verbose_name_plural = "Restore Records"
        indexes = [
            models.Index(fields=["organization", "-created_at"]),
            models.Index(fields=["organization", "status"]),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"restore:{self.status}:{self.id}"

    @property
    def duration_seconds(self):
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None
