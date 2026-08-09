import jwt as pyjwt
from django.conf import settings
from django.contrib.auth import authenticate
from django.core import signing
from django.core.mail import send_mail
from django.db.models import Q
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.core.pagination import StandardResultsPagination
from apps.core.views import OrgScopedQuerysetMixin

from . import totp as totp_utils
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
    UserSession,
)
from .permissions import IsOrganizationAdmin, IsSelfOrOrganizationAdmin, issue_step_up_token
from .serializers import (
    CustomTokenObtainPairSerializer,
    ForgotPasswordSerializer,
    LoginHistorySerializer,
    LogoutSerializer,
    PasswordResetConfirmSerializer,
    PermissionSerializer,
    ReAuthVerifySerializer,
    RolePermissionSerializer,
    RoleSerializer,
    TwoFactorDisableSerializer,
    TwoFactorEnableSerializer,
    TwoFactorLoginVerifySerializer,
    TwoFactorStatusSerializer,
    UserCreateSerializer,
    UserRoleSerializer,
    UserSerializer,
)
from .throttles import (
    ForgotPasswordRateThrottle,
    LoginRateThrottle,
    ReAuthRateThrottle,
    TwoFactorVerifyRateThrottle,
)
from .user_agent import parse_user_agent

PRE_AUTH_TOKEN_SALT = "shezad-erp.two-factor-pre-auth"
TRUSTED_DEVICE_COOKIE = "shezad_erp_trusted_device"


def _peek_jwt_claim(raw_token, claim):
    """
    Phase 7 — reads a single claim (`jti`, here) out of a JWT WITHOUT
    verifying its signature or expiry. This is intentionally read-only
    and never used for an authorization decision — its only purpose is
    finding *which* UserSession row a refresh call's incoming/outgoing
    token corresponds to, purely for bookkeeping (see
    CustomTokenRefreshView below). The token has already been fully
    verified by SimpleJWT's own serializer by the time this matters for
    anything security-sensitive.
    """
    if not raw_token:
        return None
    try:
        payload = pyjwt.decode(raw_token, options={"verify_signature": False})
    except Exception:
        return None
    return payload.get(claim)


def _revoke_session(session):
    """Phase 7 — blacklists whichever OutstandingToken (SimpleJWT's own
    token-tracking table) the session's current refresh token points to,
    then marks the UserSession row itself revoked. A session with no
    matching OutstandingToken (already rotated away and separately
    cleaned up, or never had one in dev/test data) still gets marked
    revoked either way — the UserSession row is the source of truth for
    "does this show up in the person's device list", independent of
    whatever bookkeeping table backs the actual token revocation.

    Phase 8 addition: also stamps `logout_at` on the session's
    LoginHistory row via _mark_session_logged_out, same as LogoutView
    does for a self-initiated logout — a device forced off by
    SessionRevokeView/SessionRevokeAllView/the admin action is just as
    much a "logout" for audit purposes as clicking Logout is."""
    outstanding = OutstandingToken.objects.filter(jti=session.refresh_token_jti).first()
    if outstanding is not None:
        BlacklistedToken.objects.get_or_create(token=outstanding)
    session.revoke()
    _mark_session_logged_out(session)


def _issue_pre_auth_token(user):
    """Short-lived, signed token proving phone+password already checked
    out for this user, without yet granting an access/refresh JWT pair —
    see TwoFactorLoginVerifyView, which is the only place this token is
    ever redeemed."""
    return signing.dumps({"user_id": str(user.id)}, salt=PRE_AUTH_TOKEN_SALT)


def _read_pre_auth_token(raw_token):
    ttl_minutes = getattr(settings, "TWO_FACTOR_PRE_AUTH_TTL_MINUTES", 5)
    try:
        return signing.loads(raw_token, salt=PRE_AUTH_TOKEN_SALT, max_age=ttl_minutes * 60)
    except signing.BadSignature:
        return None


def _send_otp_email(user, raw_code, subject, ttl_minutes):
    if not user.email:
        return
    send_mail(
        subject=subject,
        message=(
            f"Hello {user.full_name},\n\n"
            f"Your verification code is: {raw_code}\n\n"
            f"This code expires in {ttl_minutes} minutes. If you didn't request "
            "this, you can safely ignore this email."
        ),
        from_email=getattr(settings, "DEFAULT_FROM_EMAIL", None),
        recipient_list=[user.email],
        fail_silently=True,
    )


def _issue_and_send_login_otp(user):
    ttl_minutes = getattr(settings, "TWO_FACTOR_OTP_TTL_MINUTES", 5)
    otp, raw_code = TwoFactorOTP.issue(user, TwoFactorOTP.PURPOSE_LOGIN, ttl_minutes)
    _send_otp_email(user, raw_code, "Your Shezad Enterprise sign-in code", ttl_minutes)
    return otp


def _mark_session_logged_out(session):
    """Phase 8 — stamps `logout_at` on this session's LoginHistory row (if
    any and not already stamped), so a completed login/logout pair is
    fully recorded. Called from every place a session gets revoked:
    LogoutView, _revoke_session (used by SessionRevokeView,
    SessionRevokeAllView, and the admin bulk-revoke action)."""
    LoginHistory.objects.filter(session=session, logout_at__isnull=True).update(
        logout_at=timezone.now()
    )


def _record_failed_login(request, phone, reason=None):
    """
    Phase 8 — logs a failed login attempt for the audit trail.

    `phone` is looked up directly against the User table purely to
    classify *why* the attempt failed (SRS Phase 8's "Reason" column) —
    this classification is stored for Login History review only, never
    echoed back in the login endpoint's own response (which stays exactly
    as generic as before — "Invalid phone number or password" — so this
    doesn't create a phone-number-enumeration side channel at the login
    endpoint itself).

    `reason`, when passed explicitly (e.g. REASON_RATE_LIMITED from
    LoginView.throttled below), skips that classification — the caller
    already knows why.
    """
    candidate = User.objects.filter(phone=phone).first()
    if reason is None:
        if candidate is None:
            reason = LoginHistory.REASON_UNKNOWN_ACCOUNT
        elif not candidate.is_active:
            reason = LoginHistory.REASON_ACCOUNT_INACTIVE
        else:
            reason = LoginHistory.REASON_INVALID_PASSWORD

    user_agent_string = request.META.get("HTTP_USER_AGENT", "")
    browser, device, _ = parse_user_agent(user_agent_string)
    LoginHistory.objects.create(
        user=candidate,
        phone_attempted=phone,
        was_successful=False,
        failure_reason=reason,
        browser=browser,
        device=device,
        user_agent=user_agent_string,
        ip_address=request.META.get("REMOTE_ADDR"),
    )


def _issue_jwt_pair_for_user(user, request=None, used_two_factor=False):
    """Builds the same {"access", "refresh", "user"} shape
    CustomTokenObtainPairSerializer normally returns, used both by the
    no-2FA login path and by TwoFactorLoginVerifyView once a challenge
    has been satisfied — kept in one place so both paths stay in sync.

    Phase 7 addition: also creates the UserSession row this login
    represents (when `request` is available, to read User-Agent/IP —
    always the case from LoginView/TwoFactorLoginVerifyView; omitted
    only by tests that don't need session tracking) and stamps the new
    access token with a `session_id` claim so the frontend/backend can
    both later identify "which row in the sessions list is this very
    session" without any extra lookup.

    Phase 8 addition: also records the successful LoginHistory row for
    this same login, linked 1:1 to the UserSession just created —
    `used_two_factor` records whether this login actually completed a
    2FA challenge (TwoFactorLoginVerifyView passes True) versus signing
    in directly or via a trusted device (LoginView's no-challenge path,
    default False)."""
    refresh = RefreshToken.for_user(user)
    token = refresh.access_token
    token["organization_id"] = str(user.organization_id)
    token["full_name"] = user.full_name
    user.last_login_at = timezone.now()
    user.save(update_fields=["last_login_at"])

    if request is not None:
        user_agent_string = request.META.get("HTTP_USER_AGENT", "")
        browser, device, device_label = parse_user_agent(user_agent_string)
        ip_address = request.META.get("REMOTE_ADDR")
        session = UserSession.objects.create(
            user=user,
            refresh_token_jti=str(refresh["jti"]),
            user_agent=user_agent_string,
            device_label=device_label,
            ip_address=ip_address,
        )
        token["session_id"] = str(session.id)
        LoginHistory.objects.create(
            user=user,
            phone_attempted=user.phone,
            was_successful=True,
            used_two_factor=used_two_factor,
            session=session,
            browser=browser,
            device=device,
            user_agent=user_agent_string,
            ip_address=ip_address,
        )

    return {
        "access": str(token),
        "refresh": str(refresh),
        "user": UserSerializer(user).data,
    }


class LoginView(TokenObtainPairView):
    """
    Phase 1 / Batch 1 — Login. Phase 4 adds a 2FA challenge branch.

    POST /api/accounts/login/
    Body:   {"phone": "03001234567", "password": "...", "device_token": "..."}

    Two possible 200 shapes now:
      - No 2FA required (or a trusted `device_token` was recognized):
        {"access": "...", "refresh": "...", "user": {...}}  — same as before.
      - 2FA required: {"requires_2fa": true, "pre_auth_token": "...",
        "method": "email"|"sms"|"app"}. The frontend then calls
        POST /v1/auth/2fa/verify/ (TwoFactorLoginVerifyView) with that
        token plus a code to complete sign-in.

    Failure (401): {"success": false, "error": {"message": "Invalid phone
                    number or password.", ...}}  (see apps/core/exceptions.py)

    Still subclasses TokenObtainPairView (keeps the login-specific rate
    throttle wired up per the SRS Security requirement), but no longer
    delegates entirely to the serializer's validate() — credentials are
    checked first via `authenticate()` so that a 2FA-enabled account
    never has an access/refresh pair minted before the challenge is
    satisfied.
    """

    serializer_class = CustomTokenObtainPairSerializer
    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]

    def post(self, request, *args, **kwargs):
        phone = str(request.data.get("phone", "")).strip()
        password = request.data.get("password", "")
        user = authenticate(request, phone=phone, password=password)

        if user is None or not user.is_active:
            _record_failed_login(request, phone)
            return Response(
                {"detail": "Invalid phone number or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        two_factor = getattr(user, "two_factor", None)
        device_token = request.data.get("device_token")
        if (
            two_factor
            and two_factor.is_enabled
            and not TrustedDevice.is_trusted(user, device_token)
        ):
            pre_auth_token = _issue_pre_auth_token(user)
            if two_factor.preferred_method in (
                TwoFactorAuth.METHOD_EMAIL,
                TwoFactorAuth.METHOD_SMS,
            ):
                _issue_and_send_login_otp(user)
            return Response(
                {
                    "requires_2fa": True,
                    "pre_auth_token": pre_auth_token,
                    "method": two_factor.preferred_method,
                },
                status=status.HTTP_200_OK,
            )

        return Response(_issue_jwt_pair_for_user(user, request), status=status.HTTP_200_OK)

    def throttled(self, request, wait):
        """Phase 8 — a rate-limited attempt is still worth recording:
        repeated 429s against one phone number are exactly the kind of
        pattern Login History exists to surface. Best-effort only — if
        the request body can't be read here for any reason, the throttle
        response itself still proceeds unaffected."""
        try:
            phone = str(request.data.get("phone", "")).strip()
            if phone:
                _record_failed_login(request, phone, reason=LoginHistory.REASON_RATE_LIMITED)
        except Exception:
            pass
        return super().throttled(request, wait)


class LogoutView(APIView):
    """
    Phase 1 / Batch 1 — Logout.

    POST /api/accounts/logout/
    Body: {"refresh": "..."}

    Blacklists the given refresh token so it can never be used again to
    obtain a new access token, even if the access token in the client's
    possession has not yet expired. Requires
    "rest_framework_simplejwt.token_blacklist" in INSTALLED_APPS — see the
    settings.py instructions that accompany this batch.

    Phase 7 addition: also marks the matching UserSession row (if any)
    revoked, so a logged-out browser stops showing up in the person's
    Active Sessions list rather than lingering there as a stale, already-
    dead entry until it naturally expires off the list some other way.

    Phase 8 addition: also stamps `logout_at` on that session's
    LoginHistory row, completing the login/logout pair for the audit
    trail.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        raw_refresh = serializer.validated_data["refresh"]
        try:
            token = RefreshToken(raw_refresh)
            jti = str(token["jti"])
            token.blacklist()
        except TokenError:
            return Response(
                {"detail": "Invalid or expired refresh token."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        session = UserSession.objects.filter(
            user=request.user, refresh_token_jti=jti, revoked_at__isnull=True
        ).first()
        if session is not None:
            session.revoke()
            _mark_session_logged_out(session)
        return Response(
            {"detail": "Successfully logged out."}, status=status.HTTP_205_RESET_CONTENT
        )


class CustomTokenRefreshView(TokenRefreshView):
    """
    Phase 7 — wraps SimpleJWT's rotating refresh endpoint
    (accounts/urls.py "login/refresh/") purely to keep
    UserSession.refresh_token_jti in sync with whichever refresh token is
    currently valid.

    Because ROTATE_REFRESH_TOKENS=True (settings.py), every successful
    refresh blacklists the presented refresh token and returns a brand
    new one with a different `jti`. Without this override, a
    UserSession row would still point at the very first refresh token's
    jti — already blacklisted the moment the person's client silently
    refreshes for the first time — making "log out this device"
    (SessionRevokeView) a no-op against a token nobody holds anymore.
    Also bumps `last_seen_at`, which is what the sessions list uses as
    its "Last activity" column (see SessionListView docstring for why
    this, rather than every single API call, is what drives it).
    """

    def post(self, request, *args, **kwargs):
        old_jti = _peek_jwt_claim(str(request.data.get("refresh", "")), "jti")
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200 and old_jti:
            new_jti = _peek_jwt_claim(response.data.get("refresh", ""), "jti")
            if new_jti:
                UserSession.objects.filter(refresh_token_jti=old_jti).update(
                    refresh_token_jti=new_jti,
                    last_seen_at=timezone.now(),
                )
        return response


class ForgotPasswordView(APIView):
    """
    Phase 3 — Forgot Password (request step).

    POST /api/v1/auth/password/reset/
    Body: {"identifier": "03001234567"}   (phone or email)

    Always returns the same 200 response whether or not an account was
    found — this is deliberate (see ForgotPasswordSerializer docstring):
    the endpoint must not leak which phone numbers/emails are registered.
    If a matching, active account exists, a single-use, time-limited reset
    token is issued and emailed as a link to `${FRONTEND_URL}/reset-password/<token>`.
    Accounts with no email on file simply receive no email (there is
    nowhere to send it yet) but the response is identical either way.
    """

    permission_classes = [AllowAny]
    throttle_classes = [ForgotPasswordRateThrottle]

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        identifier = serializer.validated_data["identifier"].strip()

        user = (
            User.objects.filter(Q(phone=identifier) | Q(email__iexact=identifier))
            .filter(is_active=True)
            .first()
        )

        if user and user.email:
            ttl_minutes = getattr(settings, "PASSWORD_RESET_TOKEN_LIFETIME_MINUTES", 30)
            _, raw_token = PasswordResetToken.issue(
                user,
                ttl_minutes=ttl_minutes,
                requested_ip=request.META.get("REMOTE_ADDR"),
            )
            reset_link = f"{settings.FRONTEND_URL.rstrip('/')}/reset-password/{raw_token}"
            send_mail(
                subject="Reset your Shezad Enterprise password",
                message=(
                    f"Hello {user.full_name},\n\n"
                    f"A password reset was requested for your account. This link "
                    f"expires in {ttl_minutes} minutes and can only be used once:\n\n"
                    f"{reset_link}\n\n"
                    "If you didn't request this, you can safely ignore this email — "
                    "your password will not be changed."
                ),
                from_email=getattr(settings, "DEFAULT_FROM_EMAIL", None),
                recipient_list=[user.email],
                fail_silently=True,
            )

        return Response(
            {
                "detail": (
                    "If an account matches that phone number or email, a password "
                    "reset link has been sent."
                )
            },
            status=status.HTTP_200_OK,
        )


class PasswordResetConfirmView(APIView):
    """
    Phase 3 — Forgot Password (confirm step).

    POST /api/v1/auth/password/reset/confirm/
    Body: {"token": "...", "new_password": "..."}

    Validates the token (exists, unused, unexpired — see
    PasswordResetConfirmSerializer), sets the new password, and marks the
    token (and any other still-outstanding tokens for that user) used so
    it cannot be replayed.
    """

    permission_classes = [AllowAny]
    throttle_classes = [ForgotPasswordRateThrottle]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            {"detail": "Your password has been reset. You can now sign in."},
            status=status.HTTP_200_OK,
        )


class MeView(APIView):
    """
    Phase 1 / Batch 1 — Current user.

    GET /api/accounts/me/
    Returns the authenticated user's own profile, including their assigned
    role names. Requires a valid access token in the Authorization header
    (Bearer scheme).
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


# ---------------------------------------------------------------------------
# Phase 4 — Two-Factor Authentication
# ---------------------------------------------------------------------------


class TwoFactorLoginVerifyView(APIView):
    """
    Phase 4 — Login step 2.

    POST /v1/auth/2fa/verify/
    Body: {"pre_auth_token": "...", "code": "123456"}
       or {"pre_auth_token": "...", "backup_code": "ab12-cd34"}
       optionally + {"trust_device": true, "device_label": "Chrome on Windows"}

    Redeems the pre_auth_token LoginView issued once credentials checked
    out, verifies the supplied code (TOTP, emailed OTP, or a backup
    code), and — only now — issues the real access/refresh JWT pair.
    If `trust_device` is set, also issues a TrustedDevice token the
    frontend should send back as `device_token` on future logins to skip
    this challenge (Phase 4 — "Remember trusted device").
    """

    permission_classes = [AllowAny]
    throttle_classes = [TwoFactorVerifyRateThrottle]

    def post(self, request):
        serializer = TwoFactorLoginVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        payload = _read_pre_auth_token(data["pre_auth_token"])
        if not payload:
            return Response(
                {"detail": "This verification request has expired. Please sign in again."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            user = User.objects.select_related("two_factor").get(id=payload["user_id"])
        except User.DoesNotExist:
            return Response({"detail": "Invalid session."}, status=status.HTTP_400_BAD_REQUEST)

        two_factor = getattr(user, "two_factor", None)
        if not two_factor or not two_factor.is_enabled:
            return Response(
                {"detail": "Two-factor authentication is not enabled for this account."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        verified = self._verify(user, two_factor, data)
        if not verified:
            user_agent_string = request.META.get("HTTP_USER_AGENT", "")
            browser, device, _ = parse_user_agent(user_agent_string)
            LoginHistory.objects.create(
                user=user,
                phone_attempted=user.phone,
                was_successful=False,
                failure_reason=LoginHistory.REASON_TWO_FACTOR_INVALID,
                used_two_factor=True,
                browser=browser,
                device=device,
                user_agent=user_agent_string,
                ip_address=request.META.get("REMOTE_ADDR"),
            )
            return Response(
                {"detail": "That code is incorrect or has expired."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        response_data = _issue_jwt_pair_for_user(user, request, used_two_factor=True)

        if data.get("trust_device"):
            ttl_days = getattr(settings, "TRUSTED_DEVICE_TTL_DAYS", 30)
            _, raw_token = TrustedDevice.issue(user, data.get("device_label", ""), ttl_days)
            response_data["device_token"] = raw_token

        return Response(response_data, status=status.HTTP_200_OK)

    @staticmethod
    def _verify(user, two_factor, data):
        backup_code = data.get("backup_code", "").strip()
        if backup_code:
            code_hash = BackupCode.hash_code(backup_code)
            updated = BackupCode.objects.filter(
                user=user, code_hash=code_hash, used_at__isnull=True
            ).update(used_at=timezone.now())
            return updated > 0

        code = data.get("code", "").strip()
        if not code:
            return False

        if two_factor.preferred_method == TwoFactorAuth.METHOD_APP:
            return totp_utils.verify_totp(two_factor.totp_secret, code)

        otp = (
            TwoFactorOTP.objects.filter(
                user=user, purpose=TwoFactorOTP.PURPOSE_LOGIN, used_at__isnull=True
            )
            .order_by("-created_at")
            .first()
        )
        if not otp or not otp.is_valid or otp.code_hash != TwoFactorOTP.hash_code(code):
            if otp:
                otp.register_failed_attempt()
            return False
        otp.mark_used()
        return True


class TwoFactorResendLoginOTPView(APIView):
    """
    Phase 4 — "Didn't get a code?" resend, used on the login-step-2
    screen while unauthenticated (identified by pre_auth_token rather
    than a session, since no JWT exists yet at this point).

    POST /v1/auth/2fa/resend/
    Body: {"pre_auth_token": "..."}
    """

    permission_classes = [AllowAny]
    throttle_classes = [TwoFactorVerifyRateThrottle]

    def post(self, request):
        payload = _read_pre_auth_token(str(request.data.get("pre_auth_token", "")))
        if not payload:
            return Response(
                {"detail": "This verification request has expired. Please sign in again."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            user = User.objects.select_related("two_factor").get(id=payload["user_id"])
        except User.DoesNotExist:
            return Response({"detail": "Invalid session."}, status=status.HTTP_400_BAD_REQUEST)

        two_factor = getattr(user, "two_factor", None)
        if not two_factor or two_factor.preferred_method == TwoFactorAuth.METHOD_APP:
            return Response(
                {"detail": "This account's 2FA method doesn't support resending a code."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        _issue_and_send_login_otp(user)
        return Response({"detail": "A new code has been sent."}, status=status.HTTP_200_OK)


class TwoFactorStatusView(APIView):
    """GET /v1/auth/2fa/status/ — current 2FA configuration for the
    authenticated user, used to render Settings > Two-Factor."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        two_factor, _ = TwoFactorAuth.objects.get_or_create(user=request.user)
        data = {
            "is_enabled": two_factor.is_enabled,
            "preferred_method": two_factor.preferred_method,
            "has_app_configured": bool(two_factor.totp_secret),
            "backup_codes_remaining": BackupCode.objects.filter(
                user=request.user, used_at__isnull=True
            ).count(),
            "trusted_device_count": TrustedDevice.objects.filter(
                user=request.user, expires_at__gt=timezone.now()
            ).count(),
        }
        return Response(TwoFactorStatusSerializer(data).data)


class TwoFactorSetupAppView(APIView):
    """
    POST /v1/auth/2fa/setup/app/ — generates (or regenerates) a pending
    TOTP secret for the authenticated user and returns it plus a
    Google-Authenticator-compatible otpauth:// URI. Not active yet —
    the person must confirm one generated code via TwoFactorEnableView
    before `is_enabled` flips to True.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        two_factor, _ = TwoFactorAuth.objects.get_or_create(user=request.user)
        secret = totp_utils.generate_base32_secret()
        two_factor.totp_secret = secret
        two_factor.save(update_fields=["totp_secret"])
        uri = totp_utils.provisioning_uri(secret, account_name=request.user.phone)
        return Response({"secret": secret, "otpauth_uri": uri})


class TwoFactorSendEnableCodeView(APIView):
    """POST /v1/auth/2fa/setup/send-code/ — emails a one-time code used
    to confirm email/SMS-based 2FA during setup (Settings > Two-Factor).
    Not needed for the `app` method, which verifies a TOTP code instead."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [TwoFactorVerifyRateThrottle]

    def post(self, request):
        ttl_minutes = getattr(settings, "TWO_FACTOR_OTP_TTL_MINUTES", 5)
        _, raw_code = TwoFactorOTP.issue(request.user, TwoFactorOTP.PURPOSE_ENABLE, ttl_minutes)
        _send_otp_email(
            request.user, raw_code, "Confirm two-factor authentication", ttl_minutes
        )
        return Response({"detail": "A confirmation code has been sent."})


class TwoFactorEnableView(APIView):
    """
    POST /v1/auth/2fa/enable/
    Body: {"method": "email"|"sms"|"app", "code": "123456"}

    Confirms whichever method was just set up (see
    TwoFactorSendEnableCodeView / TwoFactorSetupAppView) and returns a
    fresh set of 10 backup codes — the only time they are ever shown in
    plaintext, so the frontend must prompt the person to save them now.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = TwoFactorEnableSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        two_factor, backup_codes = serializer.save()
        return Response(
            {
                "detail": "Two-factor authentication is now enabled.",
                "preferred_method": two_factor.preferred_method,
                "backup_codes": backup_codes,
            }
        )


class TwoFactorDisableView(APIView):
    """POST /v1/auth/2fa/disable/ — Body: {"password": "..."}. Also
    clears backup codes and trusted devices, since they're meaningless
    once 2FA itself is off."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = TwoFactorDisableSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"detail": "Two-factor authentication has been disabled."})


class BackupCodesRegenerateView(APIView):
    """POST /v1/auth/2fa/backup-codes/regenerate/ — invalidates any
    unused backup codes and issues a fresh set of 10. Requires 2FA to
    already be enabled (backup codes are meaningless otherwise)."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        two_factor = getattr(request.user, "two_factor", None)
        if not two_factor or not two_factor.is_enabled:
            return Response(
                {"detail": "Enable two-factor authentication first."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        codes = BackupCode.generate_set(request.user)
        return Response({"backup_codes": codes})


class TrustedDevicesView(APIView):
    """
    GET /v1/auth/2fa/trusted-devices/ — list active trusted devices.
    DELETE /v1/auth/2fa/trusted-devices/?device_id=<uuid> — revoke one,
    or omit `device_id` to revoke all (Phase 4 — "Logout all devices"
    for the 2FA-trust list specifically; see Phase 7 for full session
    device management).
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        devices = TrustedDevice.objects.filter(
            user=request.user, expires_at__gt=timezone.now()
        ).order_by("-last_used_at", "-created_at")
        return Response(
            [
                {
                    "id": str(d.id),
                    "label": d.label,
                    "created_at": d.created_at,
                    "last_used_at": d.last_used_at,
                    "expires_at": d.expires_at,
                }
                for d in devices
            ]
        )

    def delete(self, request):
        device_id = request.query_params.get("device_id")
        queryset = TrustedDevice.objects.filter(user=request.user)
        if device_id:
            queryset = queryset.filter(id=device_id)
        deleted_count, _ = queryset.delete()
        return Response({"revoked": deleted_count})


# ---------------------------------------------------------------------------
# Phase 5 — Re-authentication (step-up verification)
# ---------------------------------------------------------------------------


class ReAuthMethodsView(APIView):
    """GET /v1/auth/reauth/methods/ — which verification methods are
    available for the step-up dialog. Password is always available;
    OTP/backup-code only if the account has 2FA enabled."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        two_factor = getattr(request.user, "two_factor", None)
        methods = ["password"]
        if two_factor and two_factor.is_enabled:
            methods.append("otp")
        return Response(
            {
                "methods": methods,
                "require_both": getattr(settings, "STEP_UP_REQUIRE_BOTH", False),
                "ttl_minutes": getattr(settings, "STEP_UP_VERIFICATION_TTL_MINUTES", 10),
            }
        )


class ReAuthSendCodeView(APIView):
    """POST /v1/auth/reauth/send-code/ — emails a one-time code for the
    OTP option on the re-authentication dialog (only meaningful if the
    account has 2FA enabled)."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [ReAuthRateThrottle]

    def post(self, request):
        two_factor = getattr(request.user, "two_factor", None)
        if not two_factor or not two_factor.is_enabled:
            return Response(
                {"detail": "Two-factor authentication is not enabled for this account."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if two_factor.preferred_method == TwoFactorAuth.METHOD_APP:
            return Response(
                {"detail": "Use your authenticator app's current code instead."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        ttl_minutes = getattr(settings, "TWO_FACTOR_OTP_TTL_MINUTES", 5)
        _, raw_code = TwoFactorOTP.issue(request.user, TwoFactorOTP.PURPOSE_REAUTH, ttl_minutes)
        _send_otp_email(request.user, raw_code, "Your verification code", ttl_minutes)
        return Response({"detail": "A verification code has been sent."})


class ReAuthVerifyView(APIView):
    """
    Phase 5 — Re-authentication.

    POST /v1/auth/reauth/verify/
    Body: {"scope": "customers", "password": "..."}
       or {"scope": "customers", "code": "123456"}
       or {"scope": "customers", "backup_code": "ab12-cd34"}

    On success, returns a short-lived, scope-bound step-up token the
    frontend must send back as the `X-Step-Up-Token` header on requests
    to that scope's protected endpoints (see apps.accounts.permissions.
    RequiresStepUp) until it expires
    (settings.STEP_UP_VERIFICATION_TTL_MINUTES, default 10 minutes).
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [ReAuthRateThrottle]

    def post(self, request):
        serializer = ReAuthVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = request.user
        scope = data["scope"]

        if not self._verify(user, data):
            return Response(
                {"detail": "Verification failed. Please try again."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        ttl_minutes = getattr(settings, "STEP_UP_VERIFICATION_TTL_MINUTES", 10)
        token = issue_step_up_token(user, scope)
        return Response(
            {
                "step_up_token": token,
                "scope": scope,
                "expires_in_seconds": ttl_minutes * 60,
            }
        )

    @staticmethod
    def _verify(user, data):
        password = data.get("password", "").strip()
        if password:
            return user.check_password(password)

        backup_code = data.get("backup_code", "").strip()
        if backup_code:
            code_hash = BackupCode.hash_code(backup_code)
            updated = BackupCode.objects.filter(
                user=user, code_hash=code_hash, used_at__isnull=True
            ).update(used_at=timezone.now())
            return updated > 0

        code = data.get("code", "").strip()
        if not code:
            return False

        two_factor = getattr(user, "two_factor", None)
        if two_factor and two_factor.preferred_method == TwoFactorAuth.METHOD_APP:
            return totp_utils.verify_totp(two_factor.totp_secret, code)

        otp = (
            TwoFactorOTP.objects.filter(
                user=user, purpose=TwoFactorOTP.PURPOSE_REAUTH, used_at__isnull=True
            )
            .order_by("-created_at")
            .first()
        )
        if not otp or not otp.is_valid or otp.code_hash != TwoFactorOTP.hash_code(code):
            if otp:
                otp.register_failed_attempt()
            return False
        otp.mark_used()
        return True


# ---------------------------------------------------------------------------
# Phase 7 — Session Management
# ---------------------------------------------------------------------------


def _current_session_id(request):
    """The `session_id` claim stamped onto the access token that
    authenticated this very request (see _issue_jwt_pair_for_user) — used
    to mark "this device" in the sessions list and to exclude it from a
    bulk "logout all other devices" action."""
    if request.auth is None:
        return None
    payload = getattr(request.auth, "payload", {})
    return payload.get("session_id")


class SessionListView(APIView):
    """
    GET /v1/auth/sessions/ — Phase 7. Lists the authenticated user's
    active (not revoked) sessions/devices, most-recently-active first
    (UserSession.Meta.ordering), each with a browser/OS label parsed from
    its stored User-Agent, IP address, and last activity time.

    `is_current` marks whichever row corresponds to the access token used
    to make this very request (see _current_session_id above) — read from
    the token's own `session_id` claim, not inferred from IP/UA, since
    those are just display metadata and can coincidentally match across
    genuinely different sessions (two browser tabs, a shared office IP).
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        current_session_id = _current_session_id(request)
        sessions = UserSession.objects.filter(user=request.user, revoked_at__isnull=True)

        data = []
        for session in sessions:
            browser, operating_system, _ = parse_user_agent(session.user_agent)
            data.append(
                {
                    "id": str(session.id),
                    "device_label": session.device_label,
                    "browser": browser,
                    "operating_system": operating_system,
                    "ip_address": session.ip_address,
                    "created_at": session.created_at,
                    "last_seen_at": session.last_seen_at,
                    "is_current": current_session_id == str(session.id),
                }
            )
        return Response(data)


class SessionRevokeView(APIView):
    """
    DELETE /v1/auth/sessions/<session_id>/ — Phase 7 "Logout selected
    device". Blacklists the session's underlying refresh token (see
    _revoke_session above) and marks it revoked.

    A person can always revoke their own sessions
    (no extra permission needed — signing yourself out of a device you
    own is not a privileged action). Revoking *someone else's* session
    requires the `session.manage_others` permission code (SRS Phase 7 +
    Phase 11 — an Owner/Manager forcing a compromised or ex-employee
    account off every device).
    """

    permission_classes = [IsAuthenticated]

    def delete(self, request, session_id):
        session = UserSession.objects.filter(id=session_id, revoked_at__isnull=True).first()
        if session is None:
            return Response({"detail": "Session not found."}, status=status.HTTP_404_NOT_FOUND)

        is_own_session = session.user_id == request.user.id
        if not is_own_session and not request.user.has_permission_code("session.manage_others"):
            return Response(
                {"detail": "You do not have permission to revoke this session."},
                status=status.HTTP_403_FORBIDDEN,
            )

        _revoke_session(session)
        return Response({"detail": "Session revoked."}, status=status.HTTP_200_OK)


class SessionRevokeAllView(APIView):
    """
    POST /v1/auth/sessions/logout-all/ — Phase 7 "Logout all devices".
    Body: {"except_current": true}  (default true)

    Revokes every one of the authenticated user's active sessions.
    Defaults to leaving the session making this very request untouched
    (`except_current: true`) — revoking it too would invalidate the
    access token this request is authenticated with mid-flight. Pass
    `except_current: false` only for a deliberate "sign me out
    everywhere, including this device" action, after which the frontend
    should treat the person as fully logged out locally too, not just
    refresh the sessions list.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        except_current = bool(request.data.get("except_current", True))
        current_session_id = _current_session_id(request)

        sessions = UserSession.objects.filter(user=request.user, revoked_at__isnull=True)
        if except_current and current_session_id:
            sessions = sessions.exclude(id=current_session_id)

        revoked_count = 0
        for session in sessions:
            _revoke_session(session)
            revoked_count += 1
        return Response({"revoked": revoked_count})


# ---------------------------------------------------------------------------
# Phase 8 — Login History
# ---------------------------------------------------------------------------


class LoginHistoryListView(ListAPIView):
    """
    GET /v1/auth/login-history/ — Phase 8. Paginated, most-recent-first
    log of login attempts (successful and failed alike — see
    LoginHistory model docstring).

    Defaults to the signed-in person's own history. Pass
    `?user_id=<uuid>` to view someone else's, which requires the
    `security.login_history.view_others` permission code (granted to
    Owner/Manager by default — see roles.py) and is scoped to that
    user's own organization, mirroring the same self-vs-others pattern
    SessionRevokeView uses for `session.manage_others`.

    Optional `?successful=true|false` narrows to only successes or only
    failures — useful for e.g. quickly reviewing just the failed
    attempts against an account.
    """

    serializer_class = LoginHistorySerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardResultsPagination

    def get_queryset(self):
        requested_user_id = self.request.query_params.get("user_id")

        if requested_user_id and requested_user_id != str(self.request.user.id):
            if not self.request.user.has_permission_code("security.login_history.view_others"):
                return LoginHistory.objects.none()
            queryset = LoginHistory.objects.filter(
                user_id=requested_user_id,
                user__organization_id=self.request.user.organization_id,
            )
        else:
            queryset = LoginHistory.objects.filter(user=self.request.user)

        successful_param = self.request.query_params.get("successful")
        if successful_param is not None:
            queryset = queryset.filter(was_successful=successful_param.lower() == "true")

        return queryset.select_related("user")


class UserViewSet(OrgScopedQuerysetMixin, viewsets.ModelViewSet):
    queryset = User.objects.all()
    permission_classes = [IsAuthenticated, IsSelfOrOrganizationAdmin]

    def get_serializer_class(self):
        if self.action == "create":
            return UserCreateSerializer
        return UserSerializer


class RoleViewSet(OrgScopedQuerysetMixin, viewsets.ModelViewSet):
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [IsAuthenticated, IsOrganizationAdmin]


class PermissionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Global, read-only catalog of permission codes — not org-scoped
    (Database Architecture, Section 3.4), so no OrgScopedQuerysetMixin here.
    """

    queryset = Permission.objects.all().order_by("code")
    serializer_class = PermissionSerializer
    permission_classes = [IsAuthenticated]


class RolePermissionViewSet(viewsets.ModelViewSet):
    queryset = RolePermission.objects.all()
    serializer_class = RolePermissionSerializer
    permission_classes = [IsAuthenticated, IsOrganizationAdmin]

    def get_queryset(self):
        org_id = getattr(self.request.user, "organization_id", None)
        return super().get_queryset().filter(role__organization_id=org_id)


class UserRoleViewSet(viewsets.ModelViewSet):
    queryset = UserRole.objects.all()
    serializer_class = UserRoleSerializer
    permission_classes = [IsAuthenticated, IsOrganizationAdmin]

    def get_queryset(self):
        org_id = getattr(self.request.user, "organization_id", None)
        return super().get_queryset().filter(user__organization_id=org_id)
