from django.contrib.auth import password_validation
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from .models import (
    BackupCode,
    LoginHistory,
    Permission,
    Role,
    RolePermission,
    TrustedDevice,
    TwoFactorAuth,
    TwoFactorOTP,
    User,
    UserRole,
)
from . import totp as totp_utils
from .sensitive_actions import get_sensitive_action
from .tokens import read_password_reset_token


class PermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permission
        fields = ["id", "code", "description"]
        read_only_fields = ["id"]


class RoleSerializer(serializers.ModelSerializer):
    permission_codes = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = [
            "id",
            "organization",
            "name",
            "is_system_default",
            "permission_codes",
            "created_at",
            "updated_at",
        ]
        # `organization` and `is_system_default` are read-only: the view
        # (RoleViewSet.perform_create) always stamps the acting admin's own
        # organization, and every custom role created through the API is
        # never system-default — accepting either from client input would
        # let a role be planted in another tenant, or masquerade as one of
        # the protected system roles.
        read_only_fields = [
            "id",
            "organization",
            "is_system_default",
            "created_at",
            "updated_at",
            "permission_codes",
        ]

    def get_permission_codes(self, obj):
        return list(
            RolePermission.objects.filter(role=obj).values_list("permission__code", flat=True)
        )


class RolePermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = RolePermission
        fields = ["id", "role", "permission"]
        read_only_fields = ["id"]

    def validate_role(self, value):
        # Cross-tenant guard: RolePermissionViewSet's queryset is already
        # org-scoped for reads, but a PrimaryKeyRelatedField accepts any
        # Role's PK on write unless checked here — without this, a valid
        # admin in Org A could wire up permissions for a Role belonging to
        # Org B simply by knowing/guessing its UUID.
        request = self.context.get("request")
        org_id = getattr(getattr(request, "user", None), "organization_id", None)
        if org_id is not None and value.organization_id != org_id:
            raise serializers.ValidationError("That role does not belong to your organization.")
        return value


class UserRoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserRole
        fields = ["id", "user", "role", "assigned_at"]
        read_only_fields = ["id", "assigned_at"]

    def validate(self, attrs):
        # Same cross-tenant guard as RolePermissionSerializer above, plus
        # the user and role must be in the SAME organization as each
        # other, not just each individually matching the actor's org.
        request = self.context.get("request")
        org_id = getattr(getattr(request, "user", None), "organization_id", None)
        target_user = attrs.get("user") or getattr(self.instance, "user", None)
        role = attrs.get("role") or getattr(self.instance, "role", None)
        if org_id is not None and target_user is not None and target_user.organization_id != org_id:
            raise serializers.ValidationError("That user does not belong to your organization.")
        if org_id is not None and role is not None and role.organization_id != org_id:
            raise serializers.ValidationError("That role does not belong to your organization.")
        if target_user is not None and role is not None and target_user.organization_id != role.organization_id:
            raise serializers.ValidationError("The user and role must belong to the same organization.")
        return attrs


class UserSerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()
    permission_codes = serializers.SerializerMethodField()
    avatar_url = serializers.SerializerMethodField()
    is_owner = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "organization",
            "full_name",
            "phone",
            "email",
            "is_active",
            "avatar",
            "avatar_url",
            "roles",
            "is_owner",
            "permission_codes",
            "last_login_at",
            "created_at",
            "updated_at",
        ]
        # NOTE — User Profile + Permission System feature: this is the
        # general-purpose READ representation, used for list/retrieve and
        # embedded in login/me responses. It is deliberately never used
        # directly for writes (see MeUpdateSerializer / AdminUserUpdateSerializer
        # below) — `organization` in particular must never be writable
        # through any user-facing endpoint: a user changing their own
        # `organization_id` would move them into another tenant's data
        # entirely, since every other module's queryset is scoped off of
        # `request.user.organization_id` (OrgScopedQuerysetMixin). `is_active`
        # and `roles` are also read-only here for the same reason — both are
        # privileged, admin-only actions handled by their own endpoints
        # (AdminUserUpdateSerializer, UserRoleViewSet) with the extra
        # Owner-protection checks in views.py.
        read_only_fields = [
            "id",
            "organization",
            "is_active",
            "avatar",
            "avatar_url",
            "roles",
            "is_owner",
            "permission_codes",
            "last_login_at",
            "created_at",
            "updated_at",
        ]

    def get_roles(self, obj):
        return list(Role.objects.filter(user_roles__user=obj).values_list("name", flat=True))

    def get_is_owner(self, obj):
        """Whether this user holds the system-default "Owner" role — used
        by the frontend to protect the Owner from being edited/disabled/
        deleted by another admin (User & Access Management UI), mirroring
        the same check the backend itself enforces (see views.py
        _is_protected_owner)."""
        from .roles import OWNER

        return obj.is_superuser or Role.objects.filter(
            user_roles__user=obj, name=OWNER
        ).exists()

    def get_avatar_url(self, obj):
        request = self.context.get("request")
        if not obj.avatar:
            return None
        url = obj.avatar.url
        return request.build_absolute_uri(url) if request else url

    def get_permission_codes(self, obj):
        """
        Phase 6 — the frontend uses this list (not role *names*) to decide
        what to show/hide, per the same "authorize by permission code, not
        role name" principle the backend already follows (see
        apps.core.permissions.HasPermissionCode). A superuser gets every
        currently-registered code, matching how User.has_permission_code()
        already treats superusers as implicitly holding everything.
        """
        if obj.is_superuser:
            return list(Permission.objects.values_list("code", flat=True))
        return sorted(obj.get_permission_codes())


class UserCreateSerializer(serializers.ModelSerializer):
    """
    Separate create-only serializer so `password` is write-only and never
    echoed back, and so plain UserSerializer reads stay lightweight.

    `organization` is intentionally NOT accepted from the client — the
    view (UserViewSet.perform_create) always stamps the creating admin's
    own `organization_id`. Accepting it here would let anyone who can
    create users also create an account inside a different tenant simply
    by guessing/knowing another organization's UUID.
    """

    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["id", "full_name", "phone", "email", "is_active", "avatar", "password"]
        read_only_fields = ["id"]

    def validate_password(self, value):
        try:
            password_validation.validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages)) from exc
        return value

    def create(self, validated_data):
        password = validated_data.pop("password")
        # `organization` is injected by the view via save(organization=...),
        # never taken from client input — see the docstring above.
        return User.objects.create_user(password=password, **validated_data)


class MeUpdateSerializer(serializers.ModelSerializer):
    """
    My Profile — self-service edit. Deliberately a narrow field set:
    a person may update their own display info and avatar, but never
    their own `organization`, `is_active`, role, or permissions (SRS:
    "Do NOT allow a normal user to change their own role or
    permissions"). Password changes go through ChangePasswordSerializer
    instead, never through here.
    """

    class Meta:
        model = User
        fields = ["full_name", "email", "phone", "avatar"]

    def validate_phone(self, value):
        # `phone` is USERNAME_FIELD and must stay globally unique — the
        # model's own unique=True would raise an IntegrityError (500) if
        # left unchecked here; this turns that into a normal 400.
        qs = User.objects.filter(phone=value).exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("This phone number is already in use.")
        return value


class AdminUserUpdateSerializer(serializers.ModelSerializer):
    """
    Owner/Admin editing another account from User & Access Management.
    Unlike MeUpdateSerializer, `is_active` is editable here — but
    `organization` still never is (an account can never be moved to a
    different tenant), and role/permission changes still go exclusively
    through UserRoleViewSet / RolePermissionViewSet, not this serializer,
    so the Owner-protection checks in those views are always the ones
    that apply to role changes.
    """

    class Meta:
        model = User
        fields = ["full_name", "email", "phone", "is_active", "avatar"]

    def validate_phone(self, value):
        qs = User.objects.filter(phone=value).exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError("This phone number is already in use.")
        return value


class ChangePasswordSerializer(serializers.Serializer):
    """
    My Profile > Security — self-service "Change Password", distinct from
    the token-based ForgotPassword/PasswordResetConfirm flow above (that
    one is for a signed-OUT person who can't authenticate at all; this one
    is for an already-signed-in person who knows their current password).

    Requires the current password so a hijacked, still-open session alone
    isn't enough to lock the real owner out by changing it.
    """

    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)
    new_password_confirm = serializers.CharField(write_only=True)

    def validate_current_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Your current password is incorrect.")
        return value

    def validate_new_password(self, value):
        user = self.context["request"].user
        try:
            password_validation.validate_password(value, user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages)) from exc
        return value

    def validate(self, attrs):
        if attrs["new_password"] != attrs["new_password_confirm"]:
            raise serializers.ValidationError(
                {"new_password_confirm": "The new password and confirmation do not match."}
            )
        if attrs["current_password"] == attrs["new_password"]:
            raise serializers.ValidationError(
                {"new_password": "The new password must be different from your current password."}
            )
        return attrs

    def save(self):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.save(update_fields=["password"])
        return user


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Phase 1 / Batch 1 — Login.

    Issues an access/refresh JWT pair for phone + password login. Built on
    SimpleJWT's TokenObtainPairSerializer, which targets whatever
    `USERNAME_FIELD` the active user model declares. Since
    `User.USERNAME_FIELD = "phone"` (apps/accounts/models.py), this
    serializer already expects exactly {"phone": ..., "password": ...} —
    no extra field wiring is required.

    Inactive-account and wrong-credential handling are both already
    covered by SimpleJWT's default authentication rule (it checks
    `user.is_active` before issuing a token); we only override the error
    message so both cases return one clean, non-revealing message rather
    than leaking which part (phone vs password vs inactive) was wrong —
    deliberately, so the endpoint doesn't help an attacker enumerate valid
    phone numbers.
    """

    default_error_messages = {
        "no_active_account": "Invalid email/phone number or password.",
    }

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        # Keep JWT claims minimal and non-sensitive. Roles/permission codes
        # are deliberately NOT embedded here — a token is not revocable
        # per-claim once issued, so anything that can change mid-session
        # (role assignment, permissions) belongs behind the live /me/
        # endpoint instead, not baked into the token payload.
        token["organization_id"] = str(user.organization_id)
        token["full_name"] = user.full_name
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        self.user.last_login_at = timezone.now()
        self.user.save(update_fields=["last_login_at"])
        data["user"] = UserSerializer(
            self.user, context=self.context
        ).data
        return data


class LogoutSerializer(serializers.Serializer):
    """
    Phase 1 / Batch 1 — Logout.

    Validates the submitted refresh token is syntactically a token before
    the view attempts to blacklist it, so a malformed value returns a
    normal 400 validation error instead of an unhandled exception.
    """

    refresh = serializers.CharField()

    def validate_refresh(self, value):
        try:
            RefreshToken(value)
        except TokenError as exc:
            raise serializers.ValidationError("Invalid or expired refresh token.") from exc
        return value


class ForgotPasswordSerializer(serializers.Serializer):
    """
    Phase 3 (rebuilt — OTP, not a link) — Forgot Password (request/resend
    step).

    Accepts either the phone number (primary login identifier) or the
    optional email on file. Deliberately does NOT validate that the
    identifier belongs to a real account here (the view always returns
    the same generic response either way) — surfacing "no account found"
    would let an attacker enumerate registered phone numbers/emails.
    """

    identifier = serializers.CharField(
        help_text="Phone number or email address on file for the account."
    )


class PasswordResetVerifyOTPSerializer(serializers.Serializer):
    """Phase 3 (rebuilt) — Forgot Password (verify step): the same
    identifier used to request the code, plus the 6-digit code itself."""

    identifier = serializers.CharField()
    code = serializers.CharField(min_length=6, max_length=6)

    def validate_code(self, value):
        if not value.isdigit():
            raise serializers.ValidationError("Enter the 6-digit numeric code.")
        return value


class PasswordResetConfirmSerializer(serializers.Serializer):
    """
    Phase 3 (rebuilt) — Forgot Password (confirm step).

    Takes the signed `reset_token` returned by PasswordResetVerifyOTPView
    once the OTP checked out — NOT a raw OTP or emailed link/token — plus
    the new password. The reset_token itself is the proof of identity, so
    no identifier/email is accepted here at all.
    """

    reset_token = serializers.CharField()
    new_password = serializers.CharField(write_only=True)

    def validate_new_password(self, value):
        try:
            password_validation.validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages)) from exc
        return value

    def validate_reset_token(self, value):
        payload = read_password_reset_token(value)
        if not payload:
            raise serializers.ValidationError(
                "This verification has expired. Please start over."
            )
        user = User.objects.filter(id=payload["user_id"], is_active=True).first()
        if not user:
            raise serializers.ValidationError(
                "This verification has expired. Please start over."
            )
        self._user = user
        return value

    def save(self):
        user = self._user
        user.set_password(self.validated_data["new_password"])
        user.save(update_fields=["password"])
        # Any still-outstanding password-reset OTPs for this user are now
        # stale — invalidate them too (same reasoning as the old
        # link-based flow: a forgotten code from an earlier request
        # shouldn't remain usable after the password has already
        # changed).
        TwoFactorOTP.objects.filter(
            user=user, purpose=TwoFactorOTP.PURPOSE_PASSWORD_RESET, used_at__isnull=True
        ).update(used_at=timezone.now())
        return user


# ---------------------------------------------------------------------------
# Phase 9 — Owner-Verified Sensitive Actions
# ---------------------------------------------------------------------------


class OwnerActionRequestSerializer(serializers.Serializer):
    """Phase 9 — request step: which registered action, and (optionally)
    which target object it applies to."""

    action = serializers.CharField()
    # max_length matches OwnerActionOTP.target_id (accounts/models.py) —
    # bounding it here means an over-length target_id (composite bindings
    # like apps.inventory.views._stock_movement_target_id can get long)
    # fails as a clean 400 validation error instead of reaching
    # OwnerActionOTP.issue() and raising an unhandled DB-level DataError.
    target_id = serializers.CharField(required=False, allow_blank=True, default="", max_length=500)

    def validate_action(self, value):
        if not get_sensitive_action(value):
            raise serializers.ValidationError("Unknown or unsupported action.")
        return value


class OwnerActionVerifySerializer(serializers.Serializer):
    """Phase 9 — verify step: the same (action, target_id) the request
    step used, plus the 6-digit code the Owner received."""

    action = serializers.CharField()
    target_id = serializers.CharField(required=False, allow_blank=True, default="", max_length=500)
    code = serializers.CharField(min_length=6, max_length=6)

    def validate_action(self, value):
        if not get_sensitive_action(value):
            raise serializers.ValidationError("Unknown or unsupported action.")
        return value

    def validate_code(self, value):
        if not value.isdigit():
            raise serializers.ValidationError("Enter the 6-digit numeric code.")
        return value


# ---------------------------------------------------------------------------
# Phase 4 — Two-Factor Authentication
# ---------------------------------------------------------------------------


class TwoFactorStatusSerializer(serializers.Serializer):
    """Read-only shape returned by GET /v1/auth/2fa/status/ and embedded
    wherever the frontend needs to know the current 2FA configuration."""

    is_enabled = serializers.BooleanField()
    preferred_method = serializers.ChoiceField(choices=TwoFactorAuth.METHOD_CHOICES)
    has_app_configured = serializers.BooleanField()
    backup_codes_remaining = serializers.IntegerField()
    trusted_device_count = serializers.IntegerField()


class TwoFactorSetupAppSerializer(serializers.Serializer):
    """Response-only shape for POST /v1/auth/2fa/setup/app/ (generates and
    stores a pending TOTP secret; not yet active until confirmed via
    TwoFactorEnableSerializer)."""

    secret = serializers.CharField(read_only=True)
    otpauth_uri = serializers.CharField(read_only=True)


class TwoFactorEnableSerializer(serializers.Serializer):
    """Confirms a 2FA method with one valid code, flips is_enabled=True."""

    method = serializers.ChoiceField(choices=TwoFactorAuth.METHOD_CHOICES)
    code = serializers.CharField(max_length=6, min_length=6)

    def validate(self, attrs):
        user = self.context["request"].user
        two_factor, _ = TwoFactorAuth.objects.get_or_create(user=user)
        method = attrs["method"]
        code = attrs["code"]

        if method == TwoFactorAuth.METHOD_APP:
            if not two_factor.totp_secret:
                raise serializers.ValidationError(
                    "Start authenticator app setup first to generate a secret."
                )
            if not totp_utils.verify_totp(two_factor.totp_secret, code):
                raise serializers.ValidationError("That code is incorrect or has expired.")
        else:
            otp = (
                TwoFactorOTP.objects.filter(
                    user=user, purpose=TwoFactorOTP.PURPOSE_ENABLE, used_at__isnull=True
                )
                .order_by("-created_at")
                .first()
            )
            if not otp or not otp.is_valid or otp.code_hash != TwoFactorOTP.hash_code(code):
                if otp:
                    otp.register_failed_attempt()
                raise serializers.ValidationError("That code is incorrect or has expired.")
            otp.mark_used()

        attrs["two_factor"] = two_factor
        return attrs

    def save(self):
        two_factor = self.validated_data["two_factor"]
        two_factor.preferred_method = self.validated_data["method"]
        two_factor.is_enabled = True
        two_factor.enabled_at = timezone.now()
        two_factor.save(update_fields=["preferred_method", "is_enabled", "enabled_at"])
        backup_codes = BackupCode.generate_set(two_factor.user)
        return two_factor, backup_codes


class TwoFactorDisableSerializer(serializers.Serializer):
    """Requires the current password — disabling 2FA is a sensitive
    action and must not be doable with just an active session."""

    password = serializers.CharField(write_only=True)

    def validate_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Incorrect password.")
        return value

    def save(self):
        user = self.context["request"].user
        TwoFactorAuth.objects.filter(user=user).update(
            is_enabled=False, totp_secret="", enabled_at=None
        )
        BackupCode.objects.filter(user=user, used_at__isnull=True).delete()
        TrustedDevice.objects.filter(user=user).delete()
        return user


class TwoFactorLoginVerifySerializer(serializers.Serializer):
    """
    Phase 4 — Login step 2. `pre_auth_token` is the short-lived, signed
    token LoginView issues once phone+password check out but a 2FA
    challenge is still outstanding (see views.py `_issue_pre_auth_token`).
    Exactly one of `code` / `backup_code` should be supplied.
    """

    pre_auth_token = serializers.CharField()
    code = serializers.CharField(required=False, allow_blank=True)
    backup_code = serializers.CharField(required=False, allow_blank=True)
    trust_device = serializers.BooleanField(required=False, default=False)
    device_label = serializers.CharField(required=False, allow_blank=True, default="")


class ReAuthVerifySerializer(serializers.Serializer):
    """
    Phase 5 — Re-authentication. Exactly one of `password` / `code` /
    `backup_code` should be supplied, depending on which method the
    frontend's verification dialog is currently showing.
    """

    scope = serializers.CharField()
    password = serializers.CharField(required=False, allow_blank=True, write_only=True)
    code = serializers.CharField(required=False, allow_blank=True)
    backup_code = serializers.CharField(required=False, allow_blank=True)


class LoginHistorySerializer(serializers.ModelSerializer):
    """Phase 8 — read-only view of a LoginHistory row for the Login
    History page. `failure_reason` is exposed both as its raw code
    (for programmatic use) and its human label (for direct display)."""

    failure_reason_display = serializers.CharField(
        source="get_failure_reason_display", read_only=True
    )
    user_full_name = serializers.CharField(source="user.full_name", read_only=True, default="")

    class Meta:
        model = LoginHistory
        fields = [
            "id",
            "user",
            "user_full_name",
            "phone_attempted",
            "was_successful",
            "failure_reason",
            "failure_reason_display",
            "used_two_factor",
            "browser",
            "device",
            "ip_address",
            "login_at",
            "logout_at",
        ]
        read_only_fields = fields
