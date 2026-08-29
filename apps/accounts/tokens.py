"""
Short-lived, stateless signed tokens shared between serializers.py and
views.py for the OTP-based Forgot Password flow (Phase 3, rebuilt).

Same pattern already used for the 2FA pre-auth token
(_issue_pre_auth_token/_read_pre_auth_token in views.py) and the step-up
token (apps.accounts.permissions.issue_step_up_token) — a signed payload
verified purely by signature + max_age, no extra database row. Pulled out
into their own module (rather than living as view-local functions like
the pre-auth token) because PasswordResetConfirmSerializer.validate_
reset_token needs to read one without importing from views.py.
"""

from django.conf import settings
from django.core import signing

PASSWORD_RESET_TOKEN_SALT = "shezad-erp.password-reset-otp-verified"


def issue_password_reset_token(user):
    """Proof that `user` already completed OTP verification
    (PasswordResetVerifyOTPView) — redeemed exactly once, by
    PasswordResetConfirmView, to actually set the new password."""
    return signing.dumps({"user_id": str(user.id)}, salt=PASSWORD_RESET_TOKEN_SALT)


def read_password_reset_token(raw_token):
    ttl_minutes = getattr(settings, "PASSWORD_RESET_TOKEN_TTL_MINUTES", 10)
    try:
        return signing.loads(raw_token, salt=PASSWORD_RESET_TOKEN_SALT, max_age=ttl_minutes * 60)
    except signing.BadSignature:
        return None
