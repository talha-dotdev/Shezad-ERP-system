from rest_framework.throttling import SimpleRateThrottle


class LoginRateThrottle(SimpleRateThrottle):
    """
    Phase 1 / Batch 1 — brute-force protection on the login endpoint
    (SRS Section 16: "Rate limiting on authentication endpoints").

    Throttled per submitted phone number rather than per IP address alone
    (falling back to IP if no phone was even provided) — this stops an
    attacker from spraying password guesses at one specific account from
    many different IPs, which a plain AnonRateThrottle would not catch.

    Rate is configured centrally in settings.py under
    REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["login"] (see settings.py
    instructions accompanying this batch) rather than hardcoded here, so
    ops can tune it without a code change.
    """

    scope = "login"

    def get_cache_key(self, request, view):
        # `identifier` (phone or email) is the current field name; `phone`
        # is kept as a fallback so any older client still sending the
        # original {"phone": ...} shape is still throttled correctly.
        identifier = str(
            request.data.get("identifier", request.data.get("phone", ""))
        ).strip()
        ident = identifier or self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}


class ForgotPasswordRateThrottle(SimpleRateThrottle):
    """
    Phase 3 — throttles the forgot-password request endpoint per submitted
    identifier (falling back to IP), for the same brute-force/enumeration
    reasons as LoginRateThrottle above. Rate configured centrally in
    settings.py under REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["password_reset"].
    """

    scope = "password_reset"

    def get_cache_key(self, request, view):
        identifier = str(request.data.get("identifier", "")).strip().lower()
        ident = identifier or self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}


class TwoFactorVerifyRateThrottle(SimpleRateThrottle):
    """
    Phase 4 — throttles 2FA code-verification attempts (login step 2)
    per pre_auth_token rather than per IP, so brute-forcing one pending
    login challenge can't be spread across proxies, and a legitimate
    person on a shared office IP isn't punished for someone else's typos.
    Rate configured in settings.py under
    REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["two_factor_verify"].
    """

    scope = "two_factor_verify"

    def get_cache_key(self, request, view):
        token = str(request.data.get("pre_auth_token", "")).strip()
        ident = token[-32:] if token else self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}


class ReAuthRateThrottle(SimpleRateThrottle):
    """
    Phase 5 — throttles re-authentication (step-up) attempts per user, so
    guessing a password/OTP against an already-authenticated session's
    step-up check is rate-limited the same way the original login is.
    """

    scope = "reauth"

    def get_cache_key(self, request, view):
        user = getattr(request, "user", None)
        ident = str(getattr(user, "id", "")) or self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}


class OwnerActionRateThrottle(SimpleRateThrottle):
    """
    Phase 9 — throttles both the Owner-OTP request and verify endpoints
    per requesting user, the same reasoning as ReAuthRateThrottle above:
    stops either brute-forcing a pending owner-verification code or
    spamming the Owner's inbox with requests. Rate configured in
    settings.py under REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["owner_action"].
    """

    scope = "owner_action"

    def get_cache_key(self, request, view):
        user = getattr(request, "user", None)
        ident = str(getattr(user, "id", "")) or self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}
