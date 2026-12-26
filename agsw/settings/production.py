from django.core.exceptions import ImproperlyConfigured

from .base import *


def required_env(name):
    value = os.environ.get(name)

    if not value or not value.strip():
        raise ImproperlyConfigured(
            f"Required environment variable '{name}' is missing.",
        )

    return value


# ManifestStaticFilesStorage is recommended in production, to prevent
# outdated JavaScript / CSS assets being served from cache
# (e.g. after a Wagtail upgrade).
# See https://docs.djangoproject.com/en/6.1/ref/contrib/staticfiles
# /#manifeststaticfilesstorage
STORAGES = {
    **STORAGES,
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage",
            "ManifestStaticFilesStorage",
        )
    }
}


# Environment
# --------------------------------------------------
DEBUG = False

DJANGO_SECRET_KEY = required_env('DJANGO_SECRET_KEY')

PUBLIC_HOST = required_env('DJANGO_PUBLIC_HOST').strip()
PUBLIC_ORIGIN = f"https://{PUBLIC_HOST}"

ALLOWED_HOSTS = [
    PUBLIC_ORIGIN,
]


# Database
# --------------------------------------------------
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": required_env("DB_NAME"),
        "USER": required_env("DB_USER"),
        "PASSWORD": required_env("DB_PASSWORD"),
        "HOST": os.environ.get("DB_HOST", "127.0.0.1"),
        "PORT": os.environ.get("DB_PORT", "3306"),
        "OPTIONS": {
            "charset": "utf8mb4",
            "use_unicode": True,
        },
        "CONN_MAX_AGE": 60,
        "CONN_HEALTH_CHECKS": True,
    }
}


# Static
# --------------------------------------------------
STATIC_ROOT = Path(required_env("DJANGO_STATIC_ROOT"))

MEDIA_ROOT = Path(required_env("DJANGO_MEDIA_ROOT"))


# HTTPS and proxy configuration
# --------------------------------------------------
TRUST_PROXY_HEADERS = (
    os.environ.get("DJANGO_TRUST_PROXY_HEADERS", "false").lower()
    == "true"
)

SECURE_PROXY_HEADERS = (
    ("HTTP_X_FORWARDED_PROTO", "https")
    if TRUST_PROXY_HEADERS
    else None
)

TRUSTED_PROXY_IPS = (
    ("127.0.0.1",)
    if TRUST_PROXY_HEADERS
    else None
)

SECURE_SSL_REDIRECT = True

SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"

X_FRAME_OPTIONS = "SAMEORIGIN"


# HTTP Strict Transport Security
# --------------------------------------------------

SECURE_HSTS_SECONDS = int(
    os.environ.get("DJANGO_HSTS_SECONDS", "0")
)

SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False


# Session and CSRF cookies
# --------------------------------------------------

SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"

CSRF_COOKIE_SECURE = True
CSRF_COOKIE_SAMESITE = "Lax"


# Email
# --------------------------------------------------

EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

EMAIL_HOST = required_env("EMAIL_HOST")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))

EMAIL_HOST_USER = required_env("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = required_env("EMAIL_HOST_PASSWORD")

EMAIL_USE_TLS = True
EMAIL_USE_SSL = False
EMAIL_TIMEOUT = 10

DEFAULT_FROM_EMAIL = required_env("DEFAULT_FROM_EMAIL")
SERVER_EMAIL = DEFAULT_FROM_EMAIL


# Wagtail
# --------------------------------------------------

WAGTAIL_SITE_NAME = "Asset Guard Southwest"
WAGTAILADMIN_BASE_URL = PUBLIC_ORIGIN


# Inquiries
# --------------------------------------------------

INQUIRY_ADMIN_ORIGIN = PUBLIC_ORIGIN


# Search engine indexing
# --------------------------------------------------

SITE_INDEXING_ENABLED = (
    os.environ.get("SITE_INDEXING_ENABLED", "false").lower()
    == "true"
)


try:
    from .local import *
except ImportError:
    pass
