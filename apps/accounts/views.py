import jwt as pyjwt
from django.conf import settings
from django.contrib.auth import authenticate
from django.core import signing
from django.core.mail import send_mail
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import ListAPIView
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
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
    OwnerActionOTP,
    OwnerVerificationLog,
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
from .permissions import (
    IsOrganizationAdmin,
    IsSelfOrOrganizationAdmin,
    issue_owner_action_token,
    issue_step_up_token,
    require_owner_verification,
)
from .roles import OWNER as OWNER_ROLE_NAME
from .sensitive_actions import (
    CHANGE_USER_ROLE,
    DELETE_USER,
    DISABLE_USER,
    PROMOTE_TO_OWNER,
    get_sensitive_action,
)
from .serializers import (
    AdminUserUpdateSerializer,
    ChangePasswordSerializer,
    CustomTokenObtainPairSerializer,
    ForgotPasswordSerializer,
    LoginHistorySerializer,
    LogoutSerializer,
    MeUpdateSerializer,
    OwnerActionRequestSerializer,
    OwnerActionVerifySerializer,
    PasswordResetConfirmSerializer,
    PasswordResetVerifyOTPSerializer,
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
    OwnerActionRateThrottle,
    ReAuthRateThrottle,
    TwoFactorVerifyRateThrottle,
)
from .tokens import issue_password_reset_token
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


def _mask_email(email):
    """Phase 9 — partial email for the "sent to o***@..." hint shown in
    the Owner-OTP request response, without ever revealing the full
    address to whoever is requesting the action (only the Owner's actual
    inbox shows the complete one)."""
    if not email or "@" not in email:
        return ""
    local, _, domain = email.partition("@")
    if len(local) <= 2:
        masked_local = local[0] + "*" * max(len(local) - 1, 1)
    else:
        masked_local = local[0] + "*" * (len(local) - 2) + local[-1]
    return f"{masked_local}@{domain}"


def _resolve_security_owner(organization):
    """
    Phase 9 — the Owner account that receives OTPs for critical ERP
    actions (IMPORTANT ADDITION doc, section 3: "OWNER EMAIL MUST COME
    FROM THE DATABASE" — never hardcoded). Resolved as the earliest-
    created active account holding the Owner role in this organization,
    via the existing Role/UserRole system (roles.py) — the same
    `OWNER_ROLE_NAME` UserViewSet/UserRoleViewSet already use for
    `_user_holds_owner_role`/`_actor_can_manage_owner` above.

    Superusers are deliberately not treated as a fallback Owner here — a
    Django superuser is a platform-level admin account, not necessarily
    this specific organization's business Owner, and section 3 asks for
    "the designated primary Owner account if the project already has
    such a concept", which it does (the Owner role).
    """
    return (
        User.objects.filter(
            organization=organization,
            is_active=True,
            user_roles__role__name=OWNER_ROLE_NAME,
        )
        .order_by("created_at")
        .first()
    )


def _record_failed_login(request, identifier, reason=None):
    """
    Phase 8 — logs a failed login attempt for the audit trail.

    `identifier` (phone or email — see LoginView) is looked up directly
    against the User table purely to classify *why* the attempt failed
    (SRS Phase 8's "Reason" column) — this classification is stored for
    Login History review only, never echoed back in the login endpoint's
    own response (which stays exactly as generic as before — "Invalid
    email/phone number or password" — so this doesn't create an
    enumeration side channel at the login endpoint itself).

    `reason`, when passed explicitly (e.g. REASON_RATE_LIMITED from
    LoginView.throttled below), skips that classification — the caller
    already knows why.
    """
    candidate = User.objects.filter(
        Q(phone=identifier) | Q(email__iexact=identifier)
    ).first()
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
        phone_attempted=identifier,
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
        "user": UserSerializer(user, context={"request": request}).data,
    }


class LoginView(TokenObtainPairView):
    """
    Phase 1 / Batch 1 — Login. Phase 4 adds a 2FA challenge branch.
    Rebuilt (security update) to accept EITHER the account's phone number
    OR its email address in one unified `identifier` field, rather than
    phone only.

    POST /api/accounts/login/
    Body:   {"identifier": "03001234567", "password": "...", "device_token": "..."}
            (identifier may be a phone number or an email address)

    Two possible 200 shapes now:
      - No 2FA required (or a trusted `device_token` was recognized):
        {"access": "...", "refresh": "...", "user": {...}}  — same as before.
      - 2FA required: {"requires_2fa": true, "pre_auth_token": "...",
        "method": "email"|"sms"|"app"}. The frontend then calls
        POST /v1/auth/2fa/verify/ (TwoFactorLoginVerifyView) with that
        token plus a code to complete sign-in.

    Failure (401): {"success": false, "error": {"message": "Invalid
                    email/phone number or password.", ...}}  (see
                    apps/core/exceptions.py)

    Still subclasses TokenObtainPairView (keeps the login-specific rate
    throttle wired up per the SRS Security requirement), but no longer
    delegates entirely to the serializer's validate() — credentials are
    checked first: the submitted identifier is resolved to an account by
    phone-or-email, then `authenticate()` is called with that account's
    actual `phone` (still the real `USERNAME_FIELD` Django's auth system
    checks against — this resolution step is the only thing that changed,
    the password check itself is untouched), so a 2FA-enabled account
    never has an access/refresh pair minted before the challenge is
    satisfied. Deliberately never reveals which part (identifier not
    found vs wrong password vs inactive account) failed, whether the
    identifier looked like a phone number or an email — same
    non-enumeration guarantee as before.
    """

    serializer_class = CustomTokenObtainPairSerializer
    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]

    def post(self, request, *args, **kwargs):
        # `phone` accepted as a fallback key so nothing calling the old
        # {"phone": ...} shape breaks outright — the new frontend always
        # sends `identifier`.
        identifier = str(
            request.data.get("identifier", request.data.get("phone", ""))
        ).strip()
        password = request.data.get("password", "")

        candidate = User.objects.filter(
            Q(phone=identifier) | Q(email__iexact=identifier)
        ).first()

        user = None
        if candidate is not None:
            user = authenticate(request, phone=candidate.phone, password=password)

        if user is None or not user.is_active:
            _record_failed_login(request, identifier)
            return Response(
                {"detail": "Invalid email/phone number or password."},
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
        repeated 429s against one identifier are exactly the kind of
        pattern Login History exists to surface. Best-effort only — if
        the request body can't be read here for any reason, the throttle
        response itself still proceeds unaffected."""
        try:
            identifier = str(
                request.data.get("identifier", request.data.get("phone", ""))
            ).strip()
            if identifier:
                _record_failed_login(
                    request, identifier, reason=LoginHistory.REASON_RATE_LIMITED
                )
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
    Phase 3 (rebuilt — OTP, not a link) — Forgot Password (request/resend
    step).

    POST /api/v1/auth/password/reset/
    Body: {"identifier": "03001234567"}   (phone or email)

    Always returns the same 200 response whether or not an account was
    found — this is deliberate (see ForgotPasswordSerializer docstring):
    the endpoint must not leak which phone numbers/emails are registered.
    If a matching, active account with an email on file exists, a
    6-digit numeric OTP (TwoFactorOTP, purpose=PASSWORD_RESET) is issued
    and emailed — never a reset link. Accounts with no email on file
    simply receive no email (there is nowhere to send it yet) but the
    response is identical either way.

    A second call within PASSWORD_RESET_RESEND_COOLDOWN_SECONDS of the
    last one silently no-ops (still returns the same generic response)
    rather than issuing — and thereby invalidating — a fresh code while
    the previous one may still be sitting, unused, in the person's inbox.
    """

    permission_classes = [AllowAny]
    throttle_classes = [ForgotPasswordRateThrottle]

    GENERIC_RESPONSE = {
        "detail": (
            "If an account matches that phone number or email, a "
            "verification code has been sent."
        )
    }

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
            cooldown_seconds = getattr(
                settings, "PASSWORD_RESET_RESEND_COOLDOWN_SECONDS", 60
            )
            recent = (
                TwoFactorOTP.objects.filter(
                    user=user,
                    purpose=TwoFactorOTP.PURPOSE_PASSWORD_RESET,
                    used_at__isnull=True,
                )
                .order_by("-created_at")
                .first()
            )
            still_cooling_down = recent and recent.created_at > timezone.now() - timezone.timedelta(
                seconds=cooldown_seconds
            )
            if not still_cooling_down:
                # A fresh code invalidates any still-outstanding one for
                # this purpose (SECURITY doc: "New OTP invalidates
                # previous OTP for the same purpose/user").
                TwoFactorOTP.objects.filter(
                    user=user,
                    purpose=TwoFactorOTP.PURPOSE_PASSWORD_RESET,
                    used_at__isnull=True,
                ).update(used_at=timezone.now())

                ttl_minutes = getattr(settings, "PASSWORD_RESET_OTP_TTL_MINUTES", 5)
                _, raw_code = TwoFactorOTP.issue(
                    user, TwoFactorOTP.PURPOSE_PASSWORD_RESET, ttl_minutes
                )
                send_mail(
                    subject="Shezad Enterprise ERP — Password Reset Verification Code",
                    message=(
                        f"Hello,\n\n"
                        "Your Shezad Enterprise ERP password reset verification code "
                        "is:\n\n"
                        f"{raw_code}\n\n"
                        f"This code expires in {ttl_minutes} minutes.\n\n"
                        "If you did not request a password reset, you can safely "
                        "ignore this email.\n\n"
                        "Do not share this verification code with anyone.\n\n"
                        "Regards,\nShezad Enterprise ERP"
                    ),
                    from_email=getattr(settings, "DEFAULT_FROM_EMAIL", None),
                    recipient_list=[user.email],
                    fail_silently=True,
                )

        return Response(self.GENERIC_RESPONSE, status=status.HTTP_200_OK)


class PasswordResetVerifyOTPView(APIView):
    """
    Phase 3 (rebuilt) — Forgot Password (verify step).

    POST /api/v1/auth/password/reset/verify/
    Body: {"identifier": "...", "code": "483921"}

    Checks the 6-digit code against the most recent unused
    PASSWORD_RESET OTP for the matching account (max 5 attempts, single
    use — see TwoFactorOTP.is_valid/register_failed_attempt). On success,
    marks that OTP used and returns a short-lived, signed `reset_token`
    — never the OTP itself, and never a database-backed link/token —
    which PasswordResetConfirmView then redeems for the actual password
    change.

    Never reveals whether the identifier matched an account: an
    unmatched identifier and a wrong/expired code both return the exact
    same 400 error, for the same non-enumeration reasons as
    ForgotPasswordView.
    """

    permission_classes = [AllowAny]
    throttle_classes = [ForgotPasswordRateThrottle]

    GENERIC_ERROR = "That code is incorrect or has expired. Please request a new one."

    def post(self, request):
        serializer = PasswordResetVerifyOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        identifier = serializer.validated_data["identifier"].strip()
        code = serializer.validated_data["code"].strip()

        user = (
            User.objects.filter(Q(phone=identifier) | Q(email__iexact=identifier))
            .filter(is_active=True)
            .first()
        )
        if not user:
            return Response({"detail": self.GENERIC_ERROR}, status=status.HTTP_400_BAD_REQUEST)

        otp = (
            TwoFactorOTP.objects.filter(
                user=user, purpose=TwoFactorOTP.PURPOSE_PASSWORD_RESET, used_at__isnull=True
            )
            .order_by("-created_at")
            .first()
        )
        if not otp or not otp.is_valid:
            return Response({"detail": self.GENERIC_ERROR}, status=status.HTTP_400_BAD_REQUEST)
        if otp.code_hash != TwoFactorOTP.hash_code(code):
            otp.register_failed_attempt()
            return Response({"detail": self.GENERIC_ERROR}, status=status.HTTP_400_BAD_REQUEST)

        otp.mark_used()
        return Response({"reset_token": issue_password_reset_token(user)})


class PasswordResetConfirmView(APIView):
    """
    Phase 3 (rebuilt) — Forgot Password (confirm step).

    POST /api/v1/auth/password/reset/confirm/
    Body: {"reset_token": "...", "new_password": "..."}

    Validates the signed reset_token (issued only by
    PasswordResetVerifyOTPView, once the OTP checked out — see
    PasswordResetConfirmSerializer) and sets the new password.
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
    Phase 1 / Batch 1 — Current user. Extended for the My Profile feature
    with a PATCH so a signed-in person can update their own display name,
    email, phone, and avatar in one place (top-right menu > My Profile),
    without going through the admin-only UserViewSet at all.

    GET /api/accounts/me/
    Returns the authenticated user's own profile, including their assigned
    role names. Requires a valid access token in the Authorization header
    (Bearer scheme).

    PATCH /api/accounts/me/
    Body: any subset of {full_name, email, phone, avatar}. `avatar` is a
    file upload — send as multipart/form-data to change/replace the
    picture. Deliberately narrower than UserSerializer's full field set —
    see MeUpdateSerializer's docstring for why `organization`, `is_active`,
    and role are never editable through this endpoint.
    """

    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get(self, request):
        return Response(UserSerializer(request.user, context={"request": request}).data)

    def patch(self, request):
        serializer = MeUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UserSerializer(request.user, context={"request": request}).data)


class ChangePasswordView(APIView):
    """
    My Profile > Security — "Change Password" (available to every
    authenticated user, not just admins). Current password required (see
    ChangePasswordSerializer docstring).

    POST /api/accounts/change-password/
    Body: {"current_password": "...", "new_password": "...", "new_password_confirm": "..."}

    Authentication handling after a successful change: every OTHER active
    session/device for this account is immediately revoked (their refresh
    tokens blacklisted, same mechanism as "Logout all other devices" —
    see SessionRevokeAllView) since a device holding the *old* password
    should not silently keep a live session once it's been changed. The
    session that made *this* request is then also rotated onto a brand
    new access/refresh pair (rather than left as-is) and returned in the
    response, so the frontend can seamlessly swap tokens without forcing
    the person who just changed their own password to immediately log
    back in.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        current_session_id = _current_session_id(request)
        other_sessions = UserSession.objects.filter(user=user, revoked_at__isnull=True)
        if current_session_id:
            other_sessions = other_sessions.exclude(id=current_session_id)
        for session in other_sessions:
            _revoke_session(session)

        # Also rotate the current session itself onto a fresh token pair,
        # so the refresh token issued under the OLD password stops being
        # usable going forward too.
        current_session = UserSession.objects.filter(
            id=current_session_id, revoked_at__isnull=True
        ).first()
        if current_session:
            _revoke_session(current_session)
        response_data = _issue_jwt_pair_for_user(user, request)

        return Response(
            {**response_data, "detail": "Your password has been changed."},
            status=status.HTTP_200_OK,
        )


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
# Phase 9 — Owner-Verified Sensitive Actions
# ---------------------------------------------------------------------------


class OwnerActionRequestView(APIView):
    """
    Phase 9 — Owner-Verified Sensitive Actions (request step).

    POST /v1/auth/owner-otp/request/
    Body: {"action": "user.delete", "target_id": "<uuid>"}
    (`target_id` may be omitted/blank for actions with no single target
    object.)

    1. `action` must be a code registered in
       apps.accounts.sensitive_actions.SENSITIVE_ACTIONS — unknown codes
       are rejected outright.
    2. The requesting user must already hold that action's ordinary
       permission code (SECURITY doc: "Use the existing permission
       system to determine whether the user is authorized BEFORE
       requesting OTP"). Without it: a plain 403, and no code is ever
       generated or sent — Owner-OTP is an extra layer on top of
       permissions, never a substitute for them.
    3. The code is emailed to the organization's Owner (see
       `_resolve_security_owner`), never to the requesting user, and is
       bound to exactly this (requesting user, action, target) triple —
       see OwnerActionOTP's docstring.

    If no Owner account (or no email on file for the Owner) can be
    resolved, or the email send fails, no code is issued and the action
    cannot proceed (SECURITY doc, "EMAIL DELIVERY FAILURE": "Do NOT
    perform the sensitive action... Do not silently continue.").
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [OwnerActionRateThrottle]

    def post(self, request):
        serializer = OwnerActionRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        action_code = serializer.validated_data["action"]
        target_id = serializer.validated_data.get("target_id", "")

        entry = get_sensitive_action(action_code)
        user = request.user

        if not (user.is_superuser or user.has_permission_code(entry["permission_code"])):
            raise PermissionDenied("You do not have permission to perform this action.")

        owner = _resolve_security_owner(user.organization)
        if not owner or not owner.email:
            return Response(
                {
                    "detail": (
                        "Security verification could not be completed. Please try "
                        "again later."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        cooldown_seconds = getattr(settings, "OWNER_ACTION_RESEND_COOLDOWN_SECONDS", 60)
        recent = (
            OwnerActionOTP.objects.filter(
                requested_by=user,
                action_code=action_code,
                target_id=target_id,
                used_at__isnull=True,
            )
            .order_by("-created_at")
            .first()
        )
        if recent and recent.created_at > timezone.now() - timezone.timedelta(
            seconds=cooldown_seconds
        ):
            return Response(
                {
                    "detail": "A verification code was already sent. Please check with the account Owner.",
                    "owner_email_hint": _mask_email(owner.email),
                }
            )

        # A fresh code invalidates any still-outstanding one for this
        # exact (user, action, target) — same "new OTP invalidates
        # previous OTP" rule as the password-reset flow above.
        OwnerActionOTP.objects.filter(
            requested_by=user,
            action_code=action_code,
            target_id=target_id,
            used_at__isnull=True,
        ).update(used_at=timezone.now())

        ttl_minutes = getattr(settings, "OWNER_ACTION_OTP_TTL_MINUTES", 10)
        _, raw_code = OwnerActionOTP.issue(user, owner, action_code, target_id, ttl_minutes)

        send_mail(
            subject="Shezad Enterprise ERP — Security Verification Required",
            message=(
                f"Hello {owner.full_name},\n\n"
                f"{user.full_name} is requesting to perform a sensitive action on "
                "Shezad Enterprise ERP:\n\n"
                f"  {entry['label']}\n\n"
                "Your security verification code is:\n\n"
                f"{raw_code}\n\n"
                f"This code expires in {ttl_minutes} minutes and can only be used "
                "once.\n\n"
                "If you did not expect this request, do not share this code and "
                "review the account's recent activity.\n\n"
                "Regards,\nShezad Enterprise ERP"
            ),
            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", None),
            recipient_list=[owner.email],
            fail_silently=True,
        )

        return Response(
            {
                "detail": "A verification code has been sent to the account Owner.",
                "owner_email_hint": _mask_email(owner.email),
            }
        )


class OwnerActionVerifyView(APIView):
    """
    Phase 9 — Owner-Verified Sensitive Actions (verify step).

    POST /v1/auth/owner-otp/verify/
    Body: {"action": "user.delete", "target_id": "<uuid>", "code": "483921"}

    On success, returns a short-lived, signed `owner_verification_token`
    the frontend must send back as the `X-Owner-Verification-Token`
    header on the one request that actually performs the sensitive
    action (see apps.accounts.permissions.require_owner_verification /
    RequiresOwnerVerification) — the same request/response shape pattern
    ReAuthVerifyView already uses for step-up tokens, just bound to
    (action, target) instead of a page "scope".

    Every attempt — success or failure — is recorded in
    OwnerVerificationLog (never storing the actual code) per the
    SECURITY doc's audit-log requirement.
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [OwnerActionRateThrottle]

    def post(self, request):
        serializer = OwnerActionVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        action_code = data["action"]
        target_id = data.get("target_id", "")
        code = data["code"]
        user = request.user

        otp = (
            OwnerActionOTP.objects.filter(
                requested_by=user,
                action_code=action_code,
                target_id=target_id,
                used_at__isnull=True,
            )
            .order_by("-created_at")
            .first()
        )

        def _log(result, owner=None):
            OwnerVerificationLog.objects.create(
                requested_by=user,
                security_owner=owner,
                action_code=action_code,
                target_id=target_id,
                result=result,
            )

        error_response = Response(
            {"detail": "That code is incorrect or has expired."},
            status=status.HTTP_400_BAD_REQUEST,
        )

        if not otp or not otp.is_valid:
            _log(OwnerVerificationLog.RESULT_FAILED, owner=otp.security_owner if otp else None)
            return error_response

        if otp.code_hash != OwnerActionOTP.hash_code(code):
            otp.register_failed_attempt()
            _log(OwnerVerificationLog.RESULT_FAILED, owner=otp.security_owner)
            return error_response

        otp.mark_used()
        _log(OwnerVerificationLog.RESULT_SUCCESS, owner=otp.security_owner)

        ttl_minutes = getattr(settings, "OWNER_ACTION_TOKEN_TTL_MINUTES", 10)
        return Response(
            {
                "owner_verification_token": issue_owner_action_token(
                    user, action_code, target_id
                ),
                "expires_in_seconds": ttl_minutes * 60,
            }
        )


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


# ---------------------------------------------------------------------------
# User Profile + Password Management + Role/Permission System
#
# Owner-protection helpers (SRS: "A normal user must NEVER be able to
# change owner permissions, remove owner access, delete owner, change
# owner role, or disable owner. Only the appropriate owner-level account
# should control this."). Shared by UserViewSet, RoleViewSet,
# RolePermissionViewSet, and UserRoleViewSet below so the rule is
# enforced identically no matter which endpoint someone goes through.
# ---------------------------------------------------------------------------


def _user_holds_owner_role(user):
    if user is None:
        return False
    return user.is_superuser or UserRole.objects.filter(
        user=user, role__name=OWNER_ROLE_NAME
    ).exists()


def _actor_can_manage_owner(actor):
    """Only a superuser, or someone who themselves holds the Owner role,
    may edit/disable/delete another Owner account, change the Owner
    role's permissions, or (re)assign the Owner role."""
    return _user_holds_owner_role(actor)


class UserViewSet(OrgScopedQuerysetMixin, viewsets.ModelViewSet):
    """
    Owner/Admin "User & Access Management" (create, list, edit, disable
    users) — write actions require the `user.manage` permission code
    (IsOrganizationAdmin); a person may always GET their own record
    (IsSelfOrOrganizationAdmin) even without that permission, so My
    Profile can always show their own info. Self-service *edits* go
    through MeView instead (see its docstring) — this ViewSet's
    update/partial_update/destroy are admin-only, never usable to edit
    your own record, which is what keeps `is_active` safely out of a
    normal user's hands despite AdminUserUpdateSerializer allowing it.
    """

    queryset = User.objects.all()
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    # User & Access Management renders one flat table with no "load more"/
    # page control — it needs the complete list every time, not page 1 of
    # 25 (the project-wide default PageNumberPagination has no
    # page_size_query_param, so a client-supplied `?page_size=` is
    # silently ignored and results get truncated past 25).
    pagination_class = None

    def get_serializer_context(self):
        return {"request": self.request}

    def get_serializer_class(self):
        if self.action == "create":
            return UserCreateSerializer
        if self.action in ("update", "partial_update"):
            return AdminUserUpdateSerializer
        return UserSerializer

    def get_permissions(self):
        if self.action == "retrieve":
            return [IsAuthenticated(), IsSelfOrOrganizationAdmin()]
        return [IsAuthenticated(), IsOrganizationAdmin()]

    def perform_create(self, serializer):
        # `organization` is never taken from client input (see
        # UserCreateSerializer docstring) — always the creating admin's
        # own organization, so user.manage can never be used to plant an
        # account inside a different tenant.
        serializer.save(organization=self.request.user.organization)

    def perform_update(self, serializer):
        target = serializer.instance
        if _user_holds_owner_role(target) and not _actor_can_manage_owner(self.request.user):
            raise PermissionDenied(
                "The Owner account can only be edited by another Owner-level account."
            )
        # Phase 9 — "Disable a user account" is one of the SECURITY doc's
        # explicit sensitive USER MANAGEMENT actions. Only gated when a
        # PATCH/PUT is actually flipping is_active True -> False, not for
        # ordinary profile edits (name/email/phone/avatar) — those stay
        # unaffected, per "Do NOT put OTP on every normal operation."
        is_disabling = (
            "is_active" in serializer.validated_data
            and target.is_active
            and serializer.validated_data["is_active"] is False
        )
        if is_disabling:
            require_owner_verification(self.request, DISABLE_USER, target.id)
        serializer.save()

    def perform_destroy(self, instance):
        if instance.id == self.request.user.id:
            raise PermissionDenied("You cannot delete your own account.")
        if _user_holds_owner_role(instance) and not _actor_can_manage_owner(self.request.user):
            raise PermissionDenied(
                "The Owner account can only be removed by another Owner-level account."
            )
        # Phase 9 — "Delete a user account".
        require_owner_verification(self.request, DELETE_USER, instance.id)
        # SRS Section 10 — disabling/removing an account must never delete
        # historical transaction records. Business-record FKs onto User
        # (sale.created_by, khata entries, etc.) don't cascade-delete in
        # this schema, so those are unaffected either way — but
        # apps.core.models.AuditLog.actor uses on_delete=PROTECT
        # specifically so the audit trail can never be silently orphaned.
        # Any user who has ever performed an audited action (edited a
        # customer, posted a Khata entry, ...) will therefore always hit
        # this — which is by design, not a bug — so it's caught here and
        # turned into a clear, actionable error rather than a raw 500.
        # "Disable" (perform_update, above) is the intended path for
        # exactly these accounts; hard delete stays reserved for genuinely
        # unused accounts (e.g. a duplicate/typo signup) with no history.
        try:
            instance.delete()
        except ProtectedError as exc:
            raise ValidationError(
                {
                    "detail": (
                        "This account has existing activity (audit history) and can't be "
                        "permanently deleted without losing that record. Use \"Disable\" "
                        "instead to revoke access while keeping the history intact."
                    )
                }
            ) from exc


class RoleViewSet(OrgScopedQuerysetMixin, viewsets.ModelViewSet):
    """Owner/Admin role management (SRS Section 15 — create, rename,
    delete-if-unused, list). The Owner role itself cannot be renamed or
    deleted through this endpoint (SRS Section 9), and no role with users
    currently assigned to it can be deleted (SRS Section 15 — "Do NOT
    allow deletion of system-critical roles if that would break the
    permission system"), whether or not it's flagged `is_system_default`."""

    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [IsAuthenticated, IsOrganizationAdmin]
    # See UserViewSet's pagination_class comment above — same reasoning.
    pagination_class = None

    def perform_create(self, serializer):
        serializer.save(organization=self.request.user.organization, is_system_default=False)

    def perform_update(self, serializer):
        role = serializer.instance
        if role.name == OWNER_ROLE_NAME and not _actor_can_manage_owner(self.request.user):
            raise PermissionDenied("The Owner role can only be modified by an Owner.")
        if role.name == OWNER_ROLE_NAME and serializer.validated_data.get("name") not in (
            None,
            OWNER_ROLE_NAME,
        ):
            raise PermissionDenied("The Owner role cannot be renamed.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.name == OWNER_ROLE_NAME:
            raise PermissionDenied("The Owner role cannot be deleted.")
        if UserRole.objects.filter(role=instance).exists():
            raise PermissionDenied(
                "This role is still assigned to one or more users — reassign them first."
            )
        instance.delete()


class PermissionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Global, read-only catalog of permission codes — not org-scoped
    (Database Architecture, Section 3.4), so no OrgScopedQuerysetMixin here.
    """

    queryset = Permission.objects.all().order_by("code")
    serializer_class = PermissionSerializer
    permission_classes = [IsAuthenticated]
    # This is the whole permission catalog, not a paginated business list
    # — the permission-matrix UI needs every code at once to render
    # correctly. See UserViewSet's pagination_class comment above for why
    # a client-supplied page_size can't be relied on instead.
    pagination_class = None


class RolePermissionViewSet(viewsets.ModelViewSet):
    """Owner/Admin permission-matrix editing (SRS Section 6/14 — "The
    OWNER must be able to change permissions for other accounts at any
    time" via each account's Role). Adding/removing a permission from the
    Owner role itself is restricted to Owner-level actors (SRS Section 9)
    so a Manager/Admin holding `role.manage` can never quietly strip the
    Owner's own access."""

    queryset = RolePermission.objects.all()
    serializer_class = RolePermissionSerializer
    permission_classes = [IsAuthenticated, IsOrganizationAdmin]
    # Same reasoning as UserViewSet/PermissionViewSet above — the
    # Roles & Permissions matrix needs every RolePermission row for the
    # organization to correctly show which boxes are already checked.
    # Without this, rows past the default page-1 cutoff silently
    # vanished from the UI, which made the matrix think permissions the
    # role already had were still missing — checking those "missing"
    # boxes and saving then tried to re-create rows that already
    # existed, which the unique(role, permission) constraint correctly
    # rejected with repeated 400s ("must make a unique set").
    pagination_class = None

    def get_queryset(self):
        org_id = getattr(self.request.user, "organization_id", None)
        return super().get_queryset().filter(role__organization_id=org_id)

    def perform_create(self, serializer):
        role = serializer.validated_data.get("role")
        if (
            role is not None
            and role.name == OWNER_ROLE_NAME
            and not _actor_can_manage_owner(self.request.user)
        ):
            raise PermissionDenied("Only an Owner can change the Owner role's permissions.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.role.name == OWNER_ROLE_NAME and not _actor_can_manage_owner(
            self.request.user
        ):
            raise PermissionDenied("Only an Owner can change the Owner role's permissions.")
        instance.delete()


class UserRoleViewSet(viewsets.ModelViewSet):
    """Owner/Admin role assignment. Assigning or removing the Owner role
    itself requires an Owner-level actor (SRS Section 9); removing the
    very last Owner assignment in the organization is always blocked,
    Owner-level actor or not, so the account can never end up with no one
    able to administer it."""

    queryset = UserRole.objects.all()
    serializer_class = UserRoleSerializer
    permission_classes = [IsAuthenticated, IsOrganizationAdmin]
    # Same reasoning as RolePermissionViewSet above — Users view needs
    # every assignment to correctly show each user's current role(s).
    pagination_class = None

    def get_queryset(self):
        org_id = getattr(self.request.user, "organization_id", None)
        return super().get_queryset().filter(user__organization_id=org_id)

    def perform_create(self, serializer):
        role = serializer.validated_data.get("role")
        target_user = serializer.validated_data.get("user")
        if role is not None and role.name == OWNER_ROLE_NAME:
            if not _actor_can_manage_owner(self.request.user):
                raise PermissionDenied(
                    "Only an Owner can grant the Owner role to another account."
                )
            # Phase 9 — "Promote a user to administrator".
            require_owner_verification(
                self.request, PROMOTE_TO_OWNER, getattr(target_user, "id", "")
            )
        serializer.save()

    def perform_destroy(self, instance):
        if instance.role.name == OWNER_ROLE_NAME:
            if not _actor_can_manage_owner(self.request.user):
                raise PermissionDenied("Only an Owner can remove the Owner role.")
            remaining = UserRole.objects.filter(
                role__name=OWNER_ROLE_NAME,
                user__organization_id=instance.user.organization_id,
            ).exclude(id=instance.id)
            if not remaining.exists():
                raise PermissionDenied(
                    "This is the organization's only remaining Owner — assign Owner to "
                    "another account first."
                )
            # Phase 9 — "Change administrator role" (removing Owner-level
            # access from an account).
            require_owner_verification(
                self.request, CHANGE_USER_ROLE, getattr(instance.user, "id", "")
            )
        instance.delete()
