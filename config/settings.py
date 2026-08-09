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
    # Sprint 2+ apps are registered here as they are built:
    # "apps.materials",
    # "apps.inventory",
    # "apps.parties",
    # "apps.purchases",
    # "apps.sales",
    # "apps.khata",
    # "apps.employees",
    # "apps.reports",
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
# PostgreSQL configuration for production (recommended)
# For development with SQLite, comment out this block and uncomment the SQLite block below
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": config("DB_NAME", default="shezad_erp"),
        "USER": config("DB_USER", default="erp_user"),
        "PASSWORD": config("DB_PASSWORD", default=""),
        "HOST": config("DB_HOST", default="localhost"),
        "PORT": config("DB_PORT", default="5432"),
        "CONN_MAX_AGE": 600,
        "OPTIONS": {
            "connect_timeout": 10,
        },
    }
}

# SQLite configuration for development/testing only
# Uncomment this block and comment out the PostgreSQL block above for local development
# DATABASES = {
#     "default": {
#         "ENGINE": "django.db.backends.sqlite3",
#         "NAME": BASE_DIR / "db.sqlite3",
#     }
# }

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

# ---------------------------------------------------------------------------
# Django REST Framework
# ---------------------------------------------------------------------------
REST_FRAMEWORK = {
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
        "password_reset": "5/min",  # Phase 3 — prevents reset-link spam / enumeration
        "two_factor_verify": "10/min",  # Phase 4 — 2FA code-guessing protection
        "reauth": "10/min",  # Phase 5 — re-authentication (step-up) guessing protection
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
]
# ---------------------------------------------------------------------------
# Phase 3 — Forgot Password
# ---------------------------------------------------------------------------
# Base URL of the React app, used to build the "/reset-password/<token>"
# link embedded in the reset email. No trailing slash.
FRONTEND_URL = config("FRONTEND_URL", default="http://localhost:5173")
PASSWORD_RESET_TOKEN_LIFETIME_MINUTES = config(
    "PASSWORD_RESET_TOKEN_LIFETIME_MINUTES", default=30, cast=int
)

# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------
# SMTP configuration for production (sends real emails)
# For development/testing, use console backend by setting EMAIL_BACKEND in .env
EMAIL_BACKEND = config(
    "EMAIL_BACKEND", default="django.core.mail.backends.smtp.EmailBackend"
)
EMAIL_HOST = config("EMAIL_HOST", default="smtp.gmail.com")
EMAIL_PORT = config("EMAIL_PORT", default=587, cast=int)
EMAIL_HOST_USER = config("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = config("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = config("EMAIL_USE_TLS", default=True, cast=bool)
DEFAULT_FROM_EMAIL = config("DEFAULT_FROM_EMAIL", default="no-reply@shezad-erp.local")

# For development/testing: uncomment this line in .env to print emails to console instead of sending
# EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend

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
    "STEP_UP_PROTECTED_SCOPES", default="customers", cast=Csv()
)

# ---------------------------------------------------------------------------
# Business defaults (referenced by apps.core and future apps.settings)
# ---------------------------------------------------------------------------
DEFAULT_CURRENCY = config("DEFAULT_CURRENCY", default="PKR")
# ---------------------------------------------------------------------------
# Security Settings for Production
# ---------------------------------------------------------------------------
# HTTPS enforcement - set to True in production with valid SSL certificate
SECURE_SSL_REDIRECT = config("SECURE_SSL_REDIRECT", default=False, cast=bool)
SESSION_COOKIE_SECURE = config("SESSION_COOKIE_SECURE", default=False, cast=bool)
CSRF_COOKIE_SECURE = config("CSRF_COOKIE_SECURE", default=False, cast=bool)

# In production with HTTPS, enable these in .env:
# SECURE_SSL_REDIRECT=True
# SESSION_COOKIE_SECURE=True
# CSRF_COOKIE_SECURE=True
# SECURE_HSTS_SECONDS=31536000  # 1 year
# SECURE_HSTS_INCLUDE_SUBDOMAINS=True
# SECURE_HSTS_PRELOAD=True
