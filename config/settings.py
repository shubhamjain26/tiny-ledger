from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = "dev-only-not-for-production"  # noqa: S105 — take-home, no auth, no prod
DEBUG = True
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    "corsheaders",
    "django.contrib.staticfiles",
    "django.contrib.contenttypes",
    "django.contrib.auth",
    "rest_framework",
    "drf_spectacular",
    # The Django-aware part of the codebase lives in ledger.infrastructure;
    # ledger/domain/ and ledger/api/ are framework-free / framework-thin layers.
    # The AppConfig there sets label="ledger" so the app label and migration
    # location stay stable.
    "ledger.infrastructure",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
]

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "frontend_dist"]
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"
WHITENOISE_ROOT = BASE_DIR / "frontend_dist"

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
        "OPTIONS": {
            "timeout": 20,  # Wait up to 20s for SQLite write serialization
        },
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True
TIME_ZONE = "UTC"

REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "ledger.api.exception_handler.problem_details_handler",
    "DEFAULT_PAGINATION_CLASS": "ledger.api.pagination.UuidV7CursorPagination",
    "PAGE_SIZE": 50,
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Tiny Ledger",
    "DESCRIPTION": "A tiny double-entry ledger API.",
    "VERSION": "0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

# Domain constants
EXTERNAL_ACCOUNT_ID = "0190000a-0000-7000-8000-000000000000"  # Fixed UUIDv7-shaped sentinel for the External system account

CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",  # Vite dev server (local dev only)
    "http://localhost:8000",  # Same-origin when running via Docker
]

CORS_ALLOW_HEADERS = [
    "accept",
    "authorization",
    "content-type",
    "idempotency-key",
    "origin",
    "x-requested-with",
]
