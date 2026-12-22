from .base import *

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = "django-insecure-4^lx)9tor+bw&!kooz49evxr=of=y51cvk9819wbm3l77-y64f"

# SECURITY WARNING: define the correct hosts in production!
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]
# INSTALLED_APPS += [
#     "django.contrib.admin",
# ]

MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.console.EmailBackend",
    },
}

DEFAULT_FROM_EMAIL = "website@example.com"

INQUIRY_ADMIN_ORIGIN = "http://127.0.0.1:8000"

try:
    from .local import *
except ImportError:
    pass
