from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    BackupCodesRegenerateView,
    ChangePasswordView,
    CustomTokenRefreshView,
    ForgotPasswordView,
    LoginHistoryListView,
    LoginView,
    LogoutView,
    MeView,
    OwnerActionRequestView,
    OwnerActionVerifyView,
    PasswordResetConfirmView,
    PasswordResetVerifyOTPView,
    PermissionViewSet,
    ReAuthMethodsView,
    ReAuthSendCodeView,
    ReAuthVerifyView,
    RolePermissionViewSet,
    RoleViewSet,
    SessionListView,
    SessionRevokeAllView,
    SessionRevokeView,
    TrustedDevicesView,
    TwoFactorDisableView,
    TwoFactorEnableView,
    TwoFactorLoginVerifyView,
    TwoFactorResendLoginOTPView,
    TwoFactorSendEnableCodeView,
    TwoFactorSetupAppView,
    TwoFactorStatusView,
    UserRoleViewSet,
    UserViewSet,
)

app_name = "accounts"

router = DefaultRouter()
router.register(r"users", UserViewSet, basename="user")
router.register(r"roles", RoleViewSet, basename="role")
router.register(r"permissions", PermissionViewSet, basename="permission")
router.register(r"role-permissions", RolePermissionViewSet, basename="rolepermission")
router.register(r"user-roles", UserRoleViewSet, basename="userrole")

urlpatterns = [
    # --- Phase 1 / Batch 1: Authentication ---------------------------------
    path("login/", LoginView.as_view(), name="login"),
    path("login/refresh/", CustomTokenRefreshView.as_view(), name="login-refresh"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("me/", MeView.as_view(), name="me"),
    # --- My Profile: self-service password change (distinct from the
    # signed-out Forgot Password flow just below) ---------------------------
    path("change-password/", ChangePasswordView.as_view(), name="change-password"),
    # --- Phase 3: Forgot Password (OTP, rebuilt) ------------------------------
    path("password/reset/", ForgotPasswordView.as_view(), name="password-reset"),
    path(
        "password/reset/verify/",
        PasswordResetVerifyOTPView.as_view(),
        name="password-reset-verify",
    ),
    path(
        "password/reset/confirm/",
        PasswordResetConfirmView.as_view(),
        name="password-reset-confirm",
    ),
    # --- Phase 4: Two-Factor Authentication -----------------------------------
    path("2fa/verify/", TwoFactorLoginVerifyView.as_view(), name="2fa-verify"),
    path("2fa/resend/", TwoFactorResendLoginOTPView.as_view(), name="2fa-resend"),
    path("2fa/status/", TwoFactorStatusView.as_view(), name="2fa-status"),
    path("2fa/setup/app/", TwoFactorSetupAppView.as_view(), name="2fa-setup-app"),
    path(
        "2fa/setup/send-code/",
        TwoFactorSendEnableCodeView.as_view(),
        name="2fa-setup-send-code",
    ),
    path("2fa/enable/", TwoFactorEnableView.as_view(), name="2fa-enable"),
    path("2fa/disable/", TwoFactorDisableView.as_view(), name="2fa-disable"),
    path(
        "2fa/backup-codes/regenerate/",
        BackupCodesRegenerateView.as_view(),
        name="2fa-backup-codes-regenerate",
    ),
    path("2fa/trusted-devices/", TrustedDevicesView.as_view(), name="2fa-trusted-devices"),
    # --- Phase 5: Re-authentication (step-up verification) --------------------
    path("reauth/methods/", ReAuthMethodsView.as_view(), name="reauth-methods"),
    path("reauth/send-code/", ReAuthSendCodeView.as_view(), name="reauth-send-code"),
    path("reauth/verify/", ReAuthVerifyView.as_view(), name="reauth-verify"),
    # -------------------------------------------------------------------------
    # --- Phase 9: Owner-Verified Sensitive Actions -----------------------------
    path("owner-otp/request/", OwnerActionRequestView.as_view(), name="owner-otp-request"),
    path("owner-otp/verify/", OwnerActionVerifyView.as_view(), name="owner-otp-verify"),
    # -------------------------------------------------------------------------
    # --- Phase 7: Session Management -------------------------------------------
    path("sessions/", SessionListView.as_view(), name="sessions-list"),
    path("sessions/logout-all/", SessionRevokeAllView.as_view(), name="sessions-logout-all"),
    path("sessions/<uuid:session_id>/", SessionRevokeView.as_view(), name="sessions-revoke"),
    # -------------------------------------------------------------------------
    # --- Phase 8: Login History -------------------------------------------
    path("login-history/", LoginHistoryListView.as_view(), name="login-history"),
    # -------------------------------------------------------------------------
] + router.urls
