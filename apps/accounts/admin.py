from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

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


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    # This app does not use Django's PermissionsMixin (see models.py
    # docstring), so we cannot reuse DjangoUserAdmin's fieldsets as-is.
    model = User
    list_display = ("phone", "full_name", "organization", "is_active", "is_staff", "created_at")
    list_filter = ("is_active", "is_staff", "organization")
    search_fields = ("phone", "full_name", "email")
    ordering = ("phone",)
    filter_horizontal = ()
    fieldsets = (
        (None, {"fields": ("phone", "password")}),
        ("Personal info", {"fields": ("full_name", "email", "organization")}),
        ("Status", {"fields": ("is_active", "is_staff", "is_superuser")}),
        ("Important dates", {"fields": ("last_login_at",)}),
    )
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("phone", "organization", "full_name", "password1", "password2"),
            },
        ),
    )


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ("name", "organization", "is_system_default", "created_at")
    search_fields = ("name", "organization__name")
    list_filter = ("is_system_default",)


@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ("code", "description")
    search_fields = ("code", "description")


@admin.register(RolePermission)
class RolePermissionAdmin(admin.ModelAdmin):
    list_display = ("role", "permission")
    search_fields = ("role__name", "permission__code")


@admin.register(UserRole)
class UserRoleAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "assigned_at")
    search_fields = ("user__full_name", "role__name")


@admin.register(PasswordResetToken)
class PasswordResetTokenAdmin(admin.ModelAdmin):
    # Read-only: tokens are only ever created/consumed via the API flow,
    # never hand-edited. The raw token itself is never stored (see model
    # docstring), so there is nothing sensitive exposed here beyond
    # metadata useful for support/investigation (who requested it, when,
    # from where, whether it's still valid).
    list_display = ("user", "channel", "created_at", "expires_at", "used_at", "requested_ip")
    list_filter = ("channel",)
    search_fields = ("user__full_name", "user__phone", "user__email")
    readonly_fields = [f.name for f in PasswordResetToken._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(TwoFactorAuth)
class TwoFactorAuthAdmin(admin.ModelAdmin):
    list_display = ("user", "is_enabled", "preferred_method", "enabled_at")
    list_filter = ("is_enabled", "preferred_method")
    search_fields = ("user__full_name", "user__phone")
    # totp_secret is deliberately excluded from list_display/readonly view
    # exposure here — it's a live credential, not just metadata.
    readonly_fields = ("totp_secret",)


@admin.register(TwoFactorOTP)
class TwoFactorOTPAdmin(admin.ModelAdmin):
    # Read-only, same rationale as PasswordResetTokenAdmin above — only
    # the hash is stored, nothing sensitive is exposed here.
    list_display = ("user", "purpose", "created_at", "expires_at", "used_at", "attempts")
    list_filter = ("purpose",)
    search_fields = ("user__full_name", "user__phone")
    readonly_fields = [f.name for f in TwoFactorOTP._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(BackupCode)
class BackupCodeAdmin(admin.ModelAdmin):
    list_display = ("user", "created_at", "used_at")
    search_fields = ("user__full_name", "user__phone")
    readonly_fields = [f.name for f in BackupCode._meta.fields]

    def has_add_permission(self, request):
        return False


@admin.register(TrustedDevice)
class TrustedDeviceAdmin(admin.ModelAdmin):
    list_display = ("user", "label", "created_at", "last_used_at", "expires_at")
    search_fields = ("user__full_name", "user__phone", "label")
    readonly_fields = [f.name for f in TrustedDevice._meta.fields]

    def has_add_permission(self, request):
        return False


@admin.register(UserSession)
class UserSessionAdmin(admin.ModelAdmin):
    """
    Phase 7 — read-only list of every session, plus a bulk "Revoke
    selected sessions" admin action for support-desk use (e.g. a person
    calls in locked out of their own device list). Uses the same
    `_revoke_session` helper accounts.views uses for the API endpoint, so
    admin-initiated revocation blacklists the underlying refresh token
    exactly like the API does — not just a flag flip on this row.
    """

    list_display = ("user", "device_label", "ip_address", "created_at", "last_seen_at", "revoked_at")
    list_filter = ("revoked_at",)
    search_fields = ("user__full_name", "user__phone", "device_label", "ip_address")
    readonly_fields = [f.name for f in UserSession._meta.fields]
    actions = ["revoke_selected_sessions"]

    def has_add_permission(self, request):
        return False

    @admin.action(description="Revoke selected sessions")
    def revoke_selected_sessions(self, request, queryset):
        from .views import _revoke_session

        revoked = 0
        for session in queryset.filter(revoked_at__isnull=True):
            _revoke_session(session)
            revoked += 1
        self.message_user(request, f"Revoked {revoked} session(s).")


@admin.register(LoginHistory)
class LoginHistoryAdmin(admin.ModelAdmin):
    """
    Phase 8 — fully read-only (see model docstring: this is an append-
    only audit trail; even admins shouldn't be able to edit or backdate
    a row, only ever create new ones through the real login flow).
    """

    list_display = (
        "phone_attempted",
        "user",
        "was_successful",
        "failure_reason",
        "used_two_factor",
        "browser",
        "device",
        "ip_address",
        "login_at",
        "logout_at",
    )
    list_filter = ("was_successful", "failure_reason", "used_two_factor")
    search_fields = ("phone_attempted", "user__full_name", "user__phone", "ip_address")
    readonly_fields = [f.name for f in LoginHistory._meta.fields]
    date_hierarchy = "login_at"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
