from .base import *

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = "django-insecure-4^lx)9tor+bw&!kooz49evxr=of=y51cvk9819wbm3l77-y64f"

# SECURITY WARNING: define the correct hosts in production!
ALLOWED_HOSTS = [
    "127.0.0.1",
    "localhost",
    "[::1]"
]
# INSTALLED_APPS += [
#     "django.contrib.admin",
# ]

MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.console.EmailBackend",
    },
}

WAGTAILADMIN_BASE_URL = "http://localhost:8000"
INQUIRY_ADMIN_ORIGIN = WAGTAILADMIN_BASE_URL

DEFAULT_FROM_EMAIL = "website@example.com"

SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

SITE_INDEXING_ENABLED = False

try:
    from .local import *
except ImportError:
    pass
