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
    PasswordResetToken,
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
        read_only_fields = ["id", "created_at", "updated_at", "permission_codes"]

    def get_permission_codes(self, obj):
        return list(
            RolePermission.objects.filter(role=obj).values_list("permission__code", flat=True)
        )


class RolePermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = RolePermission
        fields = ["id", "role", "permission"]
        read_only_fields = ["id"]


class UserRoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserRole
        fields = ["id", "user", "role", "assigned_at"]
        read_only_fields = ["id", "assigned_at"]


class UserSerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()
    permission_codes = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "organization",
            "full_name",
            "phone",
            "email",
            "is_active",
            "roles",
            "permission_codes",
            "last_login_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "roles",
            "permission_codes",
            "last_login_at",
            "created_at",
            "updated_at",
        ]

    def get_roles(self, obj):
        return list(Role.objects.filter(user_roles__user=obj).values_list("name", flat=True))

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
    """

    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["id", "organization", "full_name", "phone", "email", "password"]
        read_only_fields = ["id"]

    def create(self, validated_data):
        password = validated_data.pop("password")
        return User.objects.create_user(password=password, **validated_data)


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
        "no_active_account": "Invalid phone number or password.",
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
        data["user"] = UserSerializer(self.user).data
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
    Phase 3 — Forgot Password (request step).

    Accepts either the phone number (primary login identifier) or the
    optional email on file. Deliberately does NOT validate that the
    identifier belongs to a real account here (the view always returns
    the same generic response either way) — surfacing "no account found"
    would let an attacker enumerate registered phone numbers/emails.
    """

    identifier = serializers.CharField(
        help_text="Phone number or email address on file for the account."
    )


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Phase 3 — Forgot Password (confirm step): raw token + new password."""

    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True)

    def validate_new_password(self, value):
        try:
            password_validation.validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages)) from exc
        return value

    def validate_token(self, value):
        token_hash = PasswordResetToken.hash_token(value)
        try:
            reset_token = PasswordResetToken.objects.select_related("user").get(
                token_hash=token_hash
            )
        except PasswordResetToken.DoesNotExist as exc:
            raise serializers.ValidationError(
                "This reset link is invalid. Please request a new one."
            ) from exc
        if not reset_token.is_valid:
            raise serializers.ValidationError(
                "This reset link has expired or was already used. Please request a new one."
            )
        self._reset_token = reset_token
        return value

    def save(self):
        reset_token = self._reset_token
        user = reset_token.user
        user.set_password(self.validated_data["new_password"])
        user.save(update_fields=["password"])
        reset_token.mark_used()
        # Any other still-outstanding reset tokens for this user are now
        # stale — invalidate them too, so an old, forgotten email link
        # can't still be used after the password has already changed.
        PasswordResetToken.objects.filter(user=user, used_at__isnull=True).update(
            used_at=timezone.now()
        )
        return user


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
