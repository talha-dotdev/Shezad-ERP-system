import hashlib
import secrets
import uuid

from django.conf import settings
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.hashers import make_password
from django.db import models
from django.utils import timezone

from apps.core.models import OrganizationScopedModel, TimeStampedModel, UUIDModel


class UserManager(BaseUserManager):
    """
    Custom manager for the phone-based User model (SRS Section 5 / Database
    Architecture Section 3.3 — phone is the primary login identifier, email
    is optional).
    """

    use_in_migrations = True

    def _create_user(self, phone, organization, password=None, **extra_fields):
        if not phone:
            raise ValueError("Users must have a phone number.")
        if organization is None:
            raise ValueError("Users must belong to an Organization.")

        user = self.model(phone=phone, organization=organization, **extra_fields)
        user.password = make_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, phone, organization, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(phone, organization, password, **extra_fields)

    def create_superuser(self, phone, organization, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        return self._create_user(phone, organization, password, **extra_fields)


class User(AbstractBaseUser, UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    System login account (Database Architecture, Section 3.3).

    Deliberately does NOT use Django's built-in PermissionsMixin
    (groups/user_permissions) — authorization for business actions is
    handled entirely through the Role/Permission/UserRole/RolePermission
    tables below, per SRS Section 5's "permission-group model, not
    hardcoded role checks" requirement. `is_staff`/`is_superuser` are kept
    only to control access to the Django admin site itself.
    """

    full_name = models.CharField(max_length=255)

    phone = models.CharField(
        max_length=20,
        unique=True,
    )

    email = models.EmailField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    last_login_at = models.DateTimeField(null=True, blank=True)

    # My Profile / User Management feature — optional profile picture,
    # same field pattern as apps.core.models.Organization.logo (an
    # ImageField served through the same /media/<path> route already
    # wired up in config/urls.py). A missing avatar is handled entirely
    # client-side (initials fallback), exactly like the Organization
    # logo already is, so no server-side default image is needed.
    avatar = models.ImageField(upload_to="user_avatars/", blank=True, null=True)

    objects = UserManager()

    USERNAME_FIELD = "phone"
    REQUIRED_FIELDS = ["full_name", "organization"]

    class Meta:
        db_table = "users"
        verbose_name = "User"
        verbose_name_plural = "Users"
        indexes = [
            models.Index(fields=["phone"]),
            models.Index(fields=["email"]),
        ]

    def __str__(self):
        return f"{self.full_name} ({self.phone})"

    # -- Permission helpers ------------------------------------------------
    def get_permission_codes(self):
        """Returns the set of permission codes held via any assigned Role."""
        return set(
            Permission.objects.filter(
                role_permissions__role__user_roles__user=self
            ).values_list("code", flat=True)
        )

    def has_permission_code(self, code):
        if self.is_superuser:
            return True
        return RolePermission.objects.filter(
            role__user_roles__user=self,
            permission__code=code,
        ).exists()

    def has_perm(self, perm, obj=None):
        return self.is_superuser

    def has_module_perms(self, app_label):
        return self.is_superuser


class Role(UUIDModel, TimeStampedModel, OrganizationScopedModel):
    """
    Organization-defined role, e.g. "Cashier", "Manager" (SRS Section 5).
    `is_system_default` distinguishes the 5 SRS-defined roles (Owner/Admin,
    Manager, Cashier/Clerk, Accountant, Auditor) from future custom roles a
    tenant might define once this becomes a multi-tenant product.
    """

    name = models.CharField(max_length=100)
    is_system_default = models.BooleanField(default=False)

    class Meta:
        db_table = "roles"
        verbose_name = "Role"
        verbose_name_plural = "Roles"
        constraints = [
            models.UniqueConstraint(fields=["organization", "name"], name="uniq_role_name_per_org"),
        ]

    def __str__(self):
        return f"{self.name} ({self.organization.name})"


class Permission(models.Model):
    """
    Global (not org-scoped) catalog of possible action codes, e.g.
    "purchase.create", "ledger.adjust", "rate.change" — the set of possible
    actions is defined by the application, not the tenant (Database
    Architecture, Section 3.4).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=100, unique=True)
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "permissions"
        verbose_name = "Permission"
        verbose_name_plural = "Permissions"

    def __str__(self):
        return self.code


class RolePermission(models.Model):
    """Junction: which Permissions a Role grants."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="role_permissions")
    permission = models.ForeignKey(
        Permission, on_delete=models.CASCADE, related_name="role_permissions"
    )

    class Meta:
        db_table = "role_permissions"
        verbose_name = "Role Permission"
        verbose_name_plural = "Role Permissions"
        constraints = [
            models.UniqueConstraint(fields=["role", "permission"], name="uniq_role_permission"),
        ]

    def __str__(self):
        return f"{self.role.name} -> {self.permission.code}"


class UserRole(models.Model):
    """
    Junction: which Roles a User holds. Modeled many-to-many (a user can
    hold more than one role) even though V1 UI may only assign one, per
    Database Architecture Section 3.4.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_roles")
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="user_roles")
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "user_roles"
        verbose_name = "User Role"
        verbose_name_plural = "User Roles"
        constraints = [
            models.UniqueConstraint(fields=["user", "role"], name="uniq_user_role"),
        ]

    def __str__(self):
        return f"{self.user.full_name} -> {self.role.name}"


class PasswordResetToken(UUIDModel, TimeStampedModel):
    """
    Phase 3 — Forgot Password / password recovery.

    Only a SHA-256 hash of the raw reset token is ever stored (same
    approach Django core uses for password hashes) — the raw token exists
    only in the one-time email link, never at rest, so a database leak
    cannot be used to reset accounts.

    `channel` distinguishes email-link resets (live in this phase) from a
    future OTP-based flow (Phase 4 architecture placeholder) without
    requiring a schema change when OTP delivery is wired in later.
    """

    CHANNEL_EMAIL = "email"
    CHANNEL_OTP = "otp"
    CHANNEL_CHOICES = [
        (CHANNEL_EMAIL, "Email link"),
        (CHANNEL_OTP, "One-time code"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="password_reset_tokens"
    )
    token_hash = models.CharField(max_length=64, unique=True, db_index=True)
    channel = models.CharField(max_length=10, choices=CHANNEL_CHOICES, default=CHANNEL_EMAIL)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    requested_ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        db_table = "password_reset_tokens"
        verbose_name = "Password Reset Token"
        verbose_name_plural = "Password Reset Tokens"
        indexes = [models.Index(fields=["user", "used_at"])]

    def __str__(self):
        return f"Reset token for {self.user.phone} (expires {self.expires_at:%Y-%m-%d %H:%M})"

    @staticmethod
    def hash_token(raw_token):
        return hashlib.sha256(raw_token.encode()).hexdigest()

    @classmethod
    def issue(cls, user, ttl_minutes, channel=CHANNEL_EMAIL, requested_ip=None):
        """Creates a new token, returning (instance, raw_token). The raw
        token is only ever available here, at creation time."""
        raw_token = secrets.token_urlsafe(32)
        instance = cls.objects.create(
            user=user,
            token_hash=cls.hash_token(raw_token),
            channel=channel,
            expires_at=timezone.now() + timezone.timedelta(minutes=ttl_minutes),
            requested_ip=requested_ip,
        )
        return instance, raw_token

    @property
    def is_valid(self):
        return self.used_at is None and self.expires_at > timezone.now()

    def mark_used(self):
        self.used_at = timezone.now()
        self.save(update_fields=["used_at"])


class TwoFactorAuth(UUIDModel, TimeStampedModel):
    """
    Phase 4 — Two-Factor Authentication settings, one row per user.

    `preferred_method` drives which challenge LoginView issues after a
    correct password: EMAIL sends a one-time code (TwoFactorOTP +
    send_mail); APP checks a TOTP code against `totp_secret`
    (Google-Authenticator-compatible — see totp.py, RFC 6238); SMS is an
    architecture-only placeholder for now (no SMS gateway is wired up),
    so choosing it behaves exactly like EMAIL until a provider is plugged
    in — swapping the delivery channel later requires no schema change,
    only a new `send_*` function alongside the existing email one.
    """

    METHOD_EMAIL = "email"
    METHOD_SMS = "sms"
    METHOD_APP = "app"
    METHOD_CHOICES = [
        (METHOD_EMAIL, "Email code"),
        (METHOD_SMS, "SMS code (coming soon)"),
        (METHOD_APP, "Authenticator app"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="two_factor"
    )
    is_enabled = models.BooleanField(default=False)
    preferred_method = models.CharField(
        max_length=10, choices=METHOD_CHOICES, default=METHOD_EMAIL
    )
    # Only populated once an authenticator app has been linked (Phase 4 —
    # "Google Authenticator compatible design"). Left blank for
    # email/SMS-only setups.
    totp_secret = models.CharField(max_length=32, blank=True)
    enabled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "two_factor_auth"
        verbose_name = "Two-Factor Auth Setting"
        verbose_name_plural = "Two-Factor Auth Settings"

    def __str__(self):
        state = "enabled" if self.is_enabled else "disabled"
        return f"2FA ({state}) for {self.user.phone}"


class TwoFactorOTP(UUIDModel, TimeStampedModel):
    """
    One-time numeric codes delivered out-of-band. Reused across three
    purposes (login challenge, enabling 2FA, and Phase 5 re-authentication)
    rather than three near-identical tables, since the validity rules
    (single use, expires, limited guess attempts) are identical for all
    three — only the delivery trigger differs, which lives in views.py.

    Only the SHA-256 hash of the code is ever stored (same pattern as
    PasswordResetToken above) — a database leak alone can't be used to
    complete a 2FA challenge.
    """

    PURPOSE_LOGIN = "login_2fa"
    PURPOSE_ENABLE = "enable_2fa"
    PURPOSE_REAUTH = "reauth"
    PURPOSE_PASSWORD_RESET = "password_reset"
    PURPOSE_CHOICES = [
        (PURPOSE_LOGIN, "Login verification"),
        (PURPOSE_ENABLE, "Enable 2FA"),
        (PURPOSE_REAUTH, "Re-authentication"),
        (PURPOSE_PASSWORD_RESET, "Password reset"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="otp_codes"
    )
    purpose = models.CharField(max_length=15, choices=PURPOSE_CHOICES)
    code_hash = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = "two_factor_otps"
        verbose_name = "Two-Factor OTP"
        verbose_name_plural = "Two-Factor OTPs"
        indexes = [models.Index(fields=["user", "purpose", "used_at"])]

    def __str__(self):
        return f"{self.get_purpose_display()} OTP for {self.user.phone}"

    @staticmethod
    def hash_code(raw_code):
        return hashlib.sha256(raw_code.encode()).hexdigest()

    @classmethod
    def issue(cls, user, purpose, ttl_minutes):
        """Creates a new code, returning (instance, raw_code) — the raw
        6-digit code is only ever available here, at issue time, exactly
        like PasswordResetToken.issue() above."""
        raw_code = f"{secrets.randbelow(1_000_000):06d}"
        instance = cls.objects.create(
            user=user,
            purpose=purpose,
            code_hash=cls.hash_code(raw_code),
            expires_at=timezone.now() + timezone.timedelta(minutes=ttl_minutes),
        )
        return instance, raw_code

    @property
    def is_valid(self):
        return (
            self.used_at is None
            and self.expires_at > timezone.now()
            and self.attempts < 5
        )

    def mark_used(self):
        self.used_at = timezone.now()
        self.save(update_fields=["used_at"])

    def register_failed_attempt(self):
        self.attempts = models.F("attempts") + 1
        self.save(update_fields=["attempts"])


class BackupCode(UUIDModel):
    """
    Phase 4 — one-time backup codes, issued 10-at-a-time whenever 2FA is
    first enabled or explicitly regenerated (Settings > Two-Factor). Each
    code is usable exactly once, as a fallback if the person loses access
    to their normal 2FA method (lost phone, no email access, etc).
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="backup_codes"
    )
    code_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True)
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "two_factor_backup_codes"
        verbose_name = "Backup Code"
        verbose_name_plural = "Backup Codes"

    def __str__(self):
        state = "used" if self.used_at else "unused"
        return f"Backup code ({state}) for {self.user.phone}"

    @staticmethod
    def hash_code(raw_code):
        return hashlib.sha256(raw_code.encode()).hexdigest()

    @classmethod
    def generate_set(cls, user, count=10):
        """Replaces any still-unused codes with a fresh set of `count`,
        returning the raw codes — only ever available here, at
        generation time, so they must be shown to the person immediately
        and can never be redisplayed later."""
        cls.objects.filter(user=user, used_at__isnull=True).delete()
        raw_codes = []
        instances = []
        for _ in range(count):
            raw = f"{secrets.token_hex(2)}-{secrets.token_hex(2)}"
            raw_codes.append(raw)
            instances.append(cls(user=user, code_hash=cls.hash_code(raw)))
        cls.objects.bulk_create(instances)
        return raw_codes


class TrustedDevice(UUIDModel):
    """
    Phase 4 — "Remember this device for 30 days". A device that has just
    completed a 2FA challenge may skip it on subsequent logins until
    `expires_at`, identified by a random token stored client-side (never
    the raw value server-side — same hash-only pattern as
    PasswordResetToken/TwoFactorOTP above).
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="trusted_devices"
    )
    token_hash = models.CharField(max_length=64, unique=True, db_index=True)
    label = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_used_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField()

    class Meta:
        db_table = "two_factor_trusted_devices"
        verbose_name = "Trusted Device"
        verbose_name_plural = "Trusted Devices"

    def __str__(self):
        return self.label or f"Trusted device for {self.user.phone}"

    @staticmethod
    def hash_token(raw_token):
        return hashlib.sha256(raw_token.encode()).hexdigest()

    @classmethod
    def issue(cls, user, label, ttl_days):
        raw_token = secrets.token_urlsafe(32)
        instance = cls.objects.create(
            user=user,
            token_hash=cls.hash_token(raw_token),
            label=(label or "")[:255],
            expires_at=timezone.now() + timezone.timedelta(days=ttl_days),
        )
        return instance, raw_token

    @classmethod
    def is_trusted(cls, user, raw_token):
        if not raw_token:
            return False
        token_hash = cls.hash_token(raw_token)
        updated = cls.objects.filter(
            user=user, token_hash=token_hash, expires_at__gt=timezone.now()
        ).update(last_used_at=timezone.now())
        return updated > 0


class UserSession(UUIDModel):
    """
    Phase 7 — Session Management: one row per issued refresh-token
    "session" (login, or a completed 2FA challenge — see
    _issue_jwt_pair_for_user in views.py), giving the person a visible,
    revocable list of "devices" they're signed in on (SRS Phase 7:
    device, browser, OS, IP, last activity; logout one device; logout
    all devices), on top of what would otherwise be an entirely
    stateless JWT session.

    `refresh_token_jti` ties this row to a specific SimpleJWT refresh
    token via its `jti` claim. Because ROTATE_REFRESH_TOKENS=True
    (settings.py), that raw token string changes on every refresh — this
    field is kept in sync with whichever refresh token is *currently*
    valid for this session by CustomTokenRefreshView (views.py), so
    revoking a session always blacklists the token the person's client
    actually still holds, not a long-since-rotated-away one.

    Revocation itself (see SessionRevokeView) blacklists the matching
    `token_blacklist.OutstandingToken` row that django-rest-framework-
    simplejwt already maintains for every refresh token it issues —
    this table only stores the jti *pointer* into that system, not a
    second, parallel revocation mechanism.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sessions"
    )
    refresh_token_jti = models.CharField(max_length=255, unique=True, db_index=True)
    user_agent = models.TextField(blank=True)
    device_label = models.CharField(max_length=255, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(auto_now_add=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "user_sessions"
        verbose_name = "User Session"
        verbose_name_plural = "User Sessions"
        indexes = [models.Index(fields=["user", "revoked_at"])]
        ordering = ["-last_seen_at"]

    def __str__(self):
        state = "revoked" if self.revoked_at else "active"
        return f"{self.device_label or 'Unknown device'} ({state}) — {self.user.phone}"

    @property
    def is_active(self):
        return self.revoked_at is None

    def revoke(self):
        self.revoked_at = timezone.now()
        self.save(update_fields=["revoked_at"])


class LoginHistory(UUIDModel):
    """
    Phase 8 — Login History.

    One row per login *attempt*, not just successful ones — SRS Phase 8
    explicitly asks for both "Successful login" and "Failed login" with a
    "Reason" on the latter, so an Owner/Manager can spot brute-force
    probing or repeated lockouts, not just see who's currently signed in
    (that's UserSession / Phase 7's job — this table is the permanent,
    append-only audit trail; rows are never deleted or edited except to
    stamp `logout_at` once the matching session actually ends).

    `user` is nullable because a failed attempt against a phone number
    that doesn't belong to any account still needs recording (e.g. to
    notice someone probing numbers that don't exist) — `phone_attempted`
    always holds whatever was actually submitted, whether or not it
    resolved to a real account. The precise `failure_reason` is only ever
    surfaced to whoever can view Login History (an Owner/Manager, or the
    person themself) — the login endpoint's own response to a failed
    attempt stays exactly as generic as before ("Invalid phone number or
    password"), so recording the detail here creates no new phone-number-
    enumeration side channel at the login endpoint itself.

    `session` links a *successful* row 1:1 to the UserSession it created
    (see _issue_jwt_pair_for_user in views.py), so `logout_at` can be
    filled in later from wherever that session eventually ends —
    LogoutView, SessionRevokeView, SessionRevokeAllView, or the admin
    bulk-revoke action all funnel through the same
    _mark_session_logged_out() helper.
    """

    REASON_UNKNOWN_ACCOUNT = "unknown_account"
    REASON_INVALID_PASSWORD = "invalid_password"
    REASON_ACCOUNT_INACTIVE = "account_inactive"
    REASON_TWO_FACTOR_INVALID = "two_factor_invalid"
    REASON_RATE_LIMITED = "rate_limited"
    REASON_CHOICES = [
        (REASON_UNKNOWN_ACCOUNT, "No account with that phone number"),
        (REASON_INVALID_PASSWORD, "Incorrect password"),
        (REASON_ACCOUNT_INACTIVE, "Account is deactivated"),
        (REASON_TWO_FACTOR_INVALID, "Incorrect or expired two-factor code"),
        (REASON_RATE_LIMITED, "Too many attempts — temporarily rate limited"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="login_history",
    )
    phone_attempted = models.CharField(max_length=32)
    was_successful = models.BooleanField()
    failure_reason = models.CharField(max_length=32, choices=REASON_CHOICES, blank=True)
    used_two_factor = models.BooleanField(default=False)
    session = models.OneToOneField(
        "accounts.UserSession",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="login_history_entry",
    )
    browser = models.CharField(max_length=64, blank=True)
    device = models.CharField(max_length=64, blank=True)
    user_agent = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    login_at = models.DateTimeField(auto_now_add=True)
    logout_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "login_history"
        verbose_name = "Login History Entry"
        verbose_name_plural = "Login History"
        ordering = ["-login_at"]
        indexes = [
            models.Index(fields=["user", "login_at"]),
            models.Index(fields=["was_successful", "login_at"]),
        ]

    def __str__(self):
        outcome = (
            "succeeded"
            if self.was_successful
            else f"failed ({self.get_failure_reason_display()})"
        )
        return f"{self.phone_attempted} — {outcome} at {self.login_at:%Y-%m-%d %H:%M}"


class OwnerActionOTP(UUIDModel, TimeStampedModel):
    """
    Phase 9 — Owner-Verified Sensitive Actions.

    For high-risk ERP operations (delete/disable a user, change an
    Owner-level role assignment, and other entries in
    apps.accounts.sensitive_actions.SENSITIVE_ACTIONS) the verification
    code is sent to the organization's designated Owner
    (`security_owner` — see `_resolve_security_owner` in views.py), never
    to the person performing the action (`requested_by`).

    Deliberately a separate table from TwoFactorOTP even though the
    hash/expire/attempt mechanics are identical (see TwoFactorOTP's own
    docstring): a TwoFactorOTP always verifies the same account it was
    issued for, while a code here is requested by one user and entered by
    a different one, and must additionally be bound to one specific
    action + target object so it can never be replayed against a
    different operation (SECURITY doc, "BIND OTP TO THE EXACT ACTION") —
    changing the target after requesting a code invalidates it for the
    new target, since `matches()`/the lookups in views.py always filter
    on the exact (requested_by, action_code, target_id) triple.
    """

    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="owner_otp_requests"
    )
    security_owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="owner_otp_approvals"
    )
    action_code = models.CharField(max_length=100)
    # Blank (not null) for actions with no single target object (e.g. a
    # bulk operation) — kept as a plain string rather than a UUID field so
    # it can match target_id values from any app's model, not just this
    # one's own tables.
    #
    # max_length=500 (not the original 64): target_id isn't always a bare
    # object id. Composite bindings like
    # apps.inventory.views._stock_movement_target_id/
    # _opening_stock_target_id concatenate a UUID (36 chars) with several
    # field=value pairs — e.g. Adjust Stock's `reason` alone is allowed up
    # to 255 chars (StockAdjustmentSerializer) — so the resulting string
    # routinely exceeded 64 characters. On Postgres that overflowed the
    # VARCHAR(64) column with an unhandled DataError ("value too long for
    # type character varying(64)") the moment OwnerActionRequestView tried
    # to create the row, which is why clicking NEXT on Receive/Adjust Stock
    # surfaced as a raw 500 ("Couldn't send a verification code") instead
    # of ever reaching the OTP screen. 500 comfortably covers every
    # current composite target_id (worst case is Adjust Stock's
    # counted_quantity+reason, well under 400 chars) with headroom for
    # future ones.
    target_id = models.CharField(max_length=500, blank=True, default="")
    code_hash = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)

    class Meta:
        db_table = "owner_action_otps"
        verbose_name = "Owner Action OTP"
        verbose_name_plural = "Owner Action OTPs"
        indexes = [
            models.Index(fields=["requested_by", "action_code", "target_id", "used_at"]),
        ]

    def __str__(self):
        return f"{self.action_code} OTP for {self.security_owner.phone} (requested by {self.requested_by.phone})"

    @staticmethod
    def hash_code(raw_code):
        return hashlib.sha256(raw_code.encode()).hexdigest()

    @classmethod
    def issue(cls, requested_by, security_owner, action_code, target_id, ttl_minutes):
        """Creates a new code, returning (instance, raw_code) — the raw
        6-digit code is only ever available here, at issue time, exactly
        like TwoFactorOTP.issue()."""
        raw_code = f"{secrets.randbelow(1_000_000):06d}"
        instance = cls.objects.create(
            requested_by=requested_by,
            security_owner=security_owner,
            action_code=action_code,
            target_id=str(target_id or ""),
            code_hash=cls.hash_code(raw_code),
            expires_at=timezone.now() + timezone.timedelta(minutes=ttl_minutes),
        )
        return instance, raw_code

    @property
    def is_valid(self):
        return (
            self.used_at is None
            and self.expires_at > timezone.now()
            and self.attempts < 5
        )

    def mark_used(self):
        self.used_at = timezone.now()
        self.save(update_fields=["used_at"])

    def register_failed_attempt(self):
        self.attempts = models.F("attempts") + 1
        self.save(update_fields=["attempts"])


class OwnerVerificationLog(UUIDModel):
    """
    Phase 9 — append-only audit trail of Owner-OTP verification outcomes
    (SECURITY doc, "AUDIT LOG"). Deliberately never stores the actual OTP
    — only that a verification for a given (requesting user, owner,
    action, target) succeeded or failed, and when.

    Kept separate from apps.core.models.AuditLog, which records CRUD on
    business records with before/after snapshots — this table instead
    records security *events* (a verification attempt), which don't fit
    that shape and don't correspond to a single business-table row.
    """

    RESULT_SUCCESS = "success"
    RESULT_FAILED = "failed"
    RESULT_CHOICES = [
        (RESULT_SUCCESS, "Verified"),
        (RESULT_FAILED, "Failed"),
    ]

    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name="owner_verification_log_entries",
    )
    security_owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    action_code = models.CharField(max_length=100)
    # Same widening as OwnerActionOTP.target_id above, for the same
    # reason — this table logs the exact target_id every verification
    # attempt was made against, so it needs to be able to hold whatever
    # OwnerActionOTP.target_id can hold.
    target_id = models.CharField(max_length=500, blank=True, default="")
    result = models.CharField(max_length=10, choices=RESULT_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "owner_verification_log"
        verbose_name = "Owner Verification Log Entry"
        verbose_name_plural = "Owner Verification Log"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["action_code", "created_at"])]

    def __str__(self):
        who = self.requested_by.phone if self.requested_by else "unknown user"
        return f"{self.action_code} — {self.result} ({who}, {self.created_at:%Y-%m-%d %H:%M})"
