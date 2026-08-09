"""
Phase 4 — Two-Factor Authentication: TOTP (Time-based One-Time Password).

Implements RFC 4226 (HOTP) / RFC 6238 (TOTP) directly with the standard
library only — no third-party dependency required. This is the exact
algorithm Google Authenticator, Authy, 1Password, etc. all speak, so a
secret + otpauth:// URI generated here scans/pastes into any of them
without any special-casing on our side.
"""
import base64
import hashlib
import hmac
import secrets
import struct
import time
import urllib.parse

DEFAULT_STEP_SECONDS = 30
DEFAULT_DIGITS = 6
DEFAULT_DRIFT_WINDOW = 1  # accept 1 step before/after to absorb clock drift


def generate_base32_secret(byte_length=20):
    """20 random bytes -> 32-char base32 secret (the conventional TOTP size)."""
    raw = secrets.token_bytes(byte_length)
    return base64.b32encode(raw).decode("utf-8")


def _hotp(secret_b32, counter, digits=DEFAULT_DIGITS):
    padding = "=" * ((8 - len(secret_b32) % 8) % 8)
    key = base64.b32decode(secret_b32.upper() + padding)
    msg = struct.pack(">Q", counter)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF
    return str(code_int % (10**digits)).zfill(digits)


def generate_totp(secret_b32, for_time=None, step=DEFAULT_STEP_SECONDS, digits=DEFAULT_DIGITS):
    for_time = time.time() if for_time is None else for_time
    counter = int(for_time // step)
    return _hotp(secret_b32, counter, digits)


def verify_totp(
    secret_b32,
    code,
    for_time=None,
    step=DEFAULT_STEP_SECONDS,
    digits=DEFAULT_DIGITS,
    window=DEFAULT_DRIFT_WINDOW,
):
    """True if `code` matches the secret within `window` steps of now (in
    either direction), so a few seconds of clock drift between the server
    and the person's phone doesn't reject a legitimate code."""
    if not code or not code.isdigit() or len(code) != digits:
        return False
    for_time = time.time() if for_time is None else for_time
    counter = int(for_time // step)
    for offset in range(-window, window + 1):
        candidate = _hotp(secret_b32, counter + offset, digits)
        if hmac.compare_digest(candidate, code):
            return True
    return False


def provisioning_uri(secret_b32, account_name, issuer="Shezad Enterprise"):
    """Standard otpauth:// URI — Google Authenticator / Authy / most
    authenticator apps can add an account directly from this string
    (usually rendered as a QR code by the frontend, but the raw text can
    also be pasted in as "manual entry")."""
    label = urllib.parse.quote(f"{issuer}:{account_name}")
    params = urllib.parse.urlencode(
        {
            "secret": secret_b32,
            "issuer": issuer,
            "algorithm": "SHA1",
            "digits": DEFAULT_DIGITS,
            "period": DEFAULT_STEP_SECONDS,
        }
    )
    return f"otpauth://totp/{label}?{params}"
