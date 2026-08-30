"""
Django settings for Shezad Enterprise ERP.

All environment-specific values are read from .env (see .env.example).
Never hardcode secrets, credentials, or environment-specific hosts here.
"""

from datetime import timedelta
from pathlib import Path

from decouple import Csv, config
from corsheaders.defaults import default_headers

BASE_DIR = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Core
# ---------------------------------------------------------------------------
SECRET_KEY = config("DJANGO_SECRET_KEY")
DEBUG = config("DJANGO_DEBUG", default=False, cast=bool)
ALLOWED_HOSTS = config("DJANGO_ALLOWED_HOSTS", default="localhost,127.0.0.1", cast=Csv())

# ---------------------------------------------------------------------------
# Applications
# ---------------------------------------------------------------------------
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",  # Required for BLACKLIST_AFTER_ROTATION (server-side JWT revocation)
    "corsheaders",
    "django_filters",
    "drf_spectacular",
]

LOCAL_APPS = [
    "apps.core",
    "apps.accounts",
    "apps.customers",  # Phase 2: Customers module (CRUD, search/filter/sort, soft-delete/archive)
    "apps.suppliers",  # Phase 3: Suppliers module for Iron Scrap Dealer ERP
    "apps.inventory",  # Inventory module (Items + Stock, Phase 1)
    "apps.employees",  # Employees / Basic HR module (Departments, Designations, Employees, Attendance)
    "apps.purchases",  # Purchases module (Purchase Orders, Goods Receipts, Returns, Supplier Bills/Payments)
    "apps.sales",  # Sales module (Sales Orders, Deliveries, Returns, Payments)
    "apps.khata",  # Khata module: payments, adjustments, loans, employee/customer/supplier ledgers
    "apps.reports",  # Reports module: read-only reporting/analysis layer over existing ERP data
    "apps.drafts",  # Pre-handover fix: generic autosave/Draft system used across every long form
    # Sprint 2+ apps are registered here as they are built:
    # "apps.materials",
    # "apps.parties",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": config("DB_NAME", default="shezad_erp"),
        "USER": config("DB_USER", default="postgres"),
        "PASSWORD": config("DB_PASSWORD", default="postgres"),
        "HOST": config("DB_HOST", default="localhost"),
        "PORT": config("DB_PORT", default="5432"),
    }
}

# ---------------------------------------------------------------------------
# Custom user model (defined in apps.accounts — see Database Architecture doc)
# ---------------------------------------------------------------------------
AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ---------------------------------------------------------------------------
# Internationalization
# ---------------------------------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = config("DEFAULT_COMPANY_TIMEZONE", default="Asia/Karachi")
USE_I18N = True
USE_TZ = True  # All datetimes stored in UTC, converted at the edge — matches DB architecture (TIMESTAMPTZ everywhere)

# ---------------------------------------------------------------------------
# Static files
# ---------------------------------------------------------------------------
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"  # Matches BIGSERIAL PK decision in DB architecture doc
STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}
# ---------------------------------------------------------------------------
# Django REST Framework
# ---------------------------------------------------------------------------
REST_FRAMEWORK = {
    "EXCEPTION_HANDLER": "apps.core.exceptions.custom_exception_handler",
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_FILTER_BACKENDS": ("django_filters.rest_framework.DjangoFilterBackend",),
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 25,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_CLASSES": (
        "rest_framework.throttling.ScopedRateThrottle",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "login": "10/min",  # Brute-force login protection — SRS Security Requirement
        "password_reset": "5/min",  # Phase 3 — prevents reset-OTP spam / enumeration
        "two_factor_verify": "10/min",  # Phase 4 — 2FA code-guessing protection
        "reauth": "10/min",  # Phase 5 — re-authentication (step-up) guessing protection
        "owner_action": "10/min",  # Phase 9 — Owner-OTP request/verify guessing protection
    },
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Shezad Enterprise ERP API",
    "DESCRIPTION": "REST API for Shezad Iron Scrap Dealer's ERP system.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

# ---------------------------------------------------------------------------
# Simple JWT
# ---------------------------------------------------------------------------
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=config("JWT_ACCESS_TOKEN_LIFETIME_MINUTES", default=15, cast=int)),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=config("JWT_REFRESH_TOKEN_LIFETIME_DAYS", default=7, cast=int)),
    "ROTATE_REFRESH_TOKENS": True,       # Old refresh token invalidated on use
    "BLACKLIST_AFTER_ROTATION": True,    # Enables server-side revocation — SRS Security Requirement
    "UPDATE_LAST_LOGIN": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
}

# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# CORS
# ---------------------------------------------------------------------------

CORS_ALLOWED_ORIGINS = config(
    "CORS_ALLOWED_ORIGINS",
    default="",
    cast=Csv(),
)

CORS_ALLOW_CREDENTIALS = True

CORS_ALLOW_HEADERS = list(default_headers) + [
    "x-step-up-token",
    # Phase 9 — Owner-Verified Sensitive Actions (see
    # apps.accounts.permissions.OWNER_ACTION_HEADER). Missing this is
    # exactly why the browser's CORS preflight rejects the header before
    # the request is even sent, regardless of whether the backend itself
    # would have accepted it.
    "x-owner-verification-token",
]
# ---------------------------------------------------------------------------
# Phase 3 — Forgot Password (OTP, rebuilt)
# ---------------------------------------------------------------------------
# No longer used to build a reset LINK — Forgot Password now emails a
# 6-digit OTP instead (see ForgotPasswordView). FRONTEND_URL is kept for
# any other place that still needs the app's own base URL.
FRONTEND_URL = config("FRONTEND_URL", default="http://localhost:5173")
# Legacy — PasswordResetToken/the old email-link flow is no longer used by
# any view, but the setting (and the table) are left in place rather than
# torn out, per "do not rebuild architecture unnecessarily".
PASSWORD_RESET_TOKEN_LIFETIME_MINUTES = config(
    "PASSWORD_RESET_TOKEN_LIFETIME_MINUTES", default=30, cast=int
)
# How long a Forgot Password OTP is valid for (SECURITY doc: "Expires
# after 5 minutes").
PASSWORD_RESET_OTP_TTL_MINUTES = config("PASSWORD_RESET_OTP_TTL_MINUTES", default=5, cast=int)
# How long the signed "reset_token" issued after a successful OTP check
# (PasswordResetVerifyOTPView) stays valid for the actual password change
# (PasswordResetConfirmView) — deliberately short; the OTP step should
# always be immediately followed by choosing a new password.
PASSWORD_RESET_TOKEN_TTL_MINUTES = config("PASSWORD_RESET_TOKEN_TTL_MINUTES", default=10, cast=int)
# Minimum time between two Forgot Password OTP requests for the same
# account (SECURITY doc: "Suggested resend cooldown: 60 seconds").
PASSWORD_RESET_RESEND_COOLDOWN_SECONDS = config(
    "PASSWORD_RESET_RESEND_COOLDOWN_SECONDS", default=60, cast=int
)

# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------
# Defaults to printing emails to the console so local/dev environments work
# with zero setup. Point EMAIL_BACKEND at
# "django.core.mail.backends.smtp.EmailBackend" (plus EMAIL_HOST/PORT/etc.
# in .env) once real SMTP credentials are available.
EMAIL_BACKEND = config(
    "EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend"
)
EMAIL_HOST = config("EMAIL_HOST", default="")
EMAIL_PORT = config("EMAIL_PORT", default=587, cast=int)
EMAIL_HOST_USER = config("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = config("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = config("EMAIL_USE_TLS", default=True, cast=bool)
DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", default="no-reply@shezad-erp.local")

# ---------------------------------------------------------------------------
# Phase 4 — Two-Factor Authentication
# ---------------------------------------------------------------------------
TWO_FACTOR_OTP_TTL_MINUTES = config("TWO_FACTOR_OTP_TTL_MINUTES", default=5, cast=int)
TWO_FACTOR_PRE_AUTH_TTL_MINUTES = config("TWO_FACTOR_PRE_AUTH_TTL_MINUTES", default=5, cast=int)
TRUSTED_DEVICE_TTL_DAYS = config("TRUSTED_DEVICE_TTL_DAYS", default=30, cast=int)

# ---------------------------------------------------------------------------
# Phase 5 — Re-authentication (step-up verification for sensitive pages)
# ---------------------------------------------------------------------------
# How long a successful re-auth ("verify it's really you") stays valid
# before the sensitive page/section asks again — SRS Phase 5 example: 10
# minutes for Customers/Khata/Reports/Settings/Payroll/Owner Settings.
STEP_UP_VERIFICATION_TTL_MINUTES = config("STEP_UP_VERIFICATION_TTL_MINUTES", default=10, cast=int)
# When True, the re-auth dialog must collect BOTH password and OTP rather
# than either one — SRS Phase 5: "Ask for Password OR OTP OR Both
# (configurable)". Off by default so accounts without 2FA enabled aren't
# locked out of their own sensitive pages.
STEP_UP_REQUIRE_BOTH = config("STEP_UP_REQUIRE_BOTH", default=False, cast=bool)
# Which frontend "scopes" (see apps.accounts.permissions.RequiresStepUp)
# currently enforce re-authentication. Customers is wired up as the first
# concrete example (apps/customers/views.py); add further scope strings
# here as Khata/Reports/Settings/Payroll/Owner-Settings modules are built,
# with no further code changes required in RequiresStepUp itself.
STEP_UP_PROTECTED_SCOPES = config(
    # DISABLED (per request): empty by default now, so Customers, Sales,
    # and Settings no longer prompt for re-authentication at all — the
    # RequiresStepUp permission checks in apps/customers/views.py,
    # apps/sales/views.py, and apps/core/views.py all become no-ops
    # automatically since none of their scopes are in this list (each
    # already does `"scope" if "scope" in STEP_UP_PROTECTED_SCOPES else
    # None`). If your local .env file has its own
    # STEP_UP_PROTECTED_SCOPES= line, remove it or set it to empty too —
    # an .env value always overrides this default.
    "STEP_UP_PROTECTED_SCOPES", default="", cast=Csv()
)

# ---------------------------------------------------------------------------
# Phase 9 — Owner-Verified Sensitive Actions
# ---------------------------------------------------------------------------
# High-risk ERP operations (see apps.accounts.sensitive_actions) require a
# code emailed to the organization's OWNER, not the person performing the
# action — these three mirror the Phase 3/5 TTL settings above but govern
# that separate flow (OwnerActionOTP / OwnerActionRequestView /
# OwnerActionVerifyView in apps/accounts).
OWNER_ACTION_OTP_TTL_MINUTES = config("OWNER_ACTION_OTP_TTL_MINUTES", default=10, cast=int)
# How long a verified owner_verification_token may be presented to the
# protected endpoint that actually performs the action.
OWNER_ACTION_TOKEN_TTL_MINUTES = config("OWNER_ACTION_TOKEN_TTL_MINUTES", default=10, cast=int)
OWNER_ACTION_RESEND_COOLDOWN_SECONDS = config(
    "OWNER_ACTION_RESEND_COOLDOWN_SECONDS", default=60, cast=int
)

# ---------------------------------------------------------------------------
# Business defaults (referenced by apps.core and future apps.settings)
# ---------------------------------------------------------------------------
DEFAULT_CURRENCY = config("DEFAULT_CURRENCY", default="PKR")

# ---------------------------------------------------------------------------
# Backup & Recovery (Settings -> Backup & Recovery)
# ---------------------------------------------------------------------------
# Storage backend for the actual .dump files: "local" (dev / single-server
# with durable disk) or "s3" (any S3-compatible object storage -- AWS S3,
# Supabase Storage's S3-compatible endpoint, Backblaze B2, R2, MinIO, etc).
# See apps/core/backup/storage.py.
BACKUP_STORAGE_BACKEND = config("BACKUP_STORAGE_BACKEND", default="local")
BACKUP_LOCAL_DIR = config("BACKUP_LOCAL_DIR", default=str(BASE_DIR / "backups_storage"))

BACKUP_S3_BUCKET = config("BACKUP_S3_BUCKET", default="")
BACKUP_S3_REGION = config("BACKUP_S3_REGION", default="")
BACKUP_S3_ENDPOINT_URL = config("BACKUP_S3_ENDPOINT_URL", default="")
BACKUP_S3_ACCESS_KEY_ID = config("BACKUP_S3_ACCESS_KEY_ID", default="")
BACKUP_S3_SECRET_ACCESS_KEY = config("BACKUP_S3_SECRET_ACCESS_KEY", default="")
# How long a signed download URL for an S3-backed backup stays valid.
BACKUP_S3_SIGNED_URL_TTL_SECONDS = config("BACKUP_S3_SIGNED_URL_TTL_SECONDS", default=300, cast=int)

# Path to the pg_dump binary. Only needs overriding if it is not on PATH,
# or if the server's default pg_dump does not match the PostgreSQL/
# Supabase server version (pg_dump should be the same major version as
# the server it is dumping from).
PG_DUMP_PATH = config("PG_DUMP_PATH", default="pg_dump")

# ---------------------------------------------------------------------------
# Restore & Recovery (Settings -> Backup & Recovery -> Restore)
# ---------------------------------------------------------------------------
# Hard kill switch. Restore is completely inert -- the initiate endpoint
# refuses every request with a clear error -- unless this is explicitly
# set to True. Off by default on purpose: a freshly-deployed environment
# should never be able to trigger a restore without someone deliberately
# opting in first.
BACKUP_RESTORE_ENABLED = config("BACKUP_RESTORE_ENABLED", default=False, cast=bool)

# Maximum size for an Owner-uploaded .dump file (Restore -> "Upload a
# backup"). Deliberately separate from DATA_UPLOAD_MAX_MEMORY_SIZE (which
# governs ordinary form/JSON bodies) since a database backup can
# legitimately be large.
MAX_BACKUP_UPLOAD_SIZE_MB = config("MAX_BACKUP_UPLOAD_SIZE_MB", default=500, cast=int)

# Both backup and restore are scoped to this one schema only -- see
# apps/core/backup/service.py. Verified (Aug 2026) that every model in
# every app in this project uses a plain, unqualified db_table with no
# search_path override anywhere in this settings file, so -- provided the
# connecting Postgres role itself has the default search_path -- 100% of
# this ERP's own data lives here. Never widen this without re-verifying
# that against the live Supabase role (SHOW search_path;) first --
# Supabase's own auth/storage/realtime schemas live in the same database
# and must never be touched by this feature.
BACKUP_DATABASE_SCHEMA = config("BACKUP_DATABASE_SCHEMA", default="public")

# Path to the pg_restore binary -- same reasoning as PG_DUMP_PATH above.
# Should be the same PostgreSQL client tools install as pg_dump (they
# ship together).
PG_RESTORE_PATH = config("PG_RESTORE_PATH", default="pg_restore")
