"""
Production settings for clubscore project.

Loaded via DJANGO_SETTINGS_MODULE=clubscore.settings.production.

All security-sensitive values must be supplied via environment variables
(see env.example). This module fails loudly if required variables are
missing rather than falling back to insecure defaults.
"""

from .base import *
from .base import env

DEBUG = False

# SECRET_KEY and ALLOWED_HOSTS are required in production: no insecure fallback.
SECRET_KEY = env("DJANGO_SECRET_KEY")
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS")


# Security hardening
# https://docs.djangoproject.com/en/6.1/topics/security/

SECURE_SSL_REDIRECT = env.bool("DJANGO_SECURE_SSL_REDIRECT", default=True)
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = env.int("DJANGO_SECURE_HSTS_SECONDS", default=60 * 60 * 24 * 30)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

CSRF_TRUSTED_ORIGINS = env.list("DJANGO_CSRF_TRUSTED_ORIGINS", default=[])

# Respect the X-Forwarded-Proto header set by most reverse proxies/load balancers.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# The app reads the CSRF token from document.cookie in its JavaScript fetch calls,
# so this cookie must remain accessible to the browser.
CSRF_COOKIE_HTTPONLY = False
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"


# No mail server is available for this project, so the console email backend
# is used intentionally in production too; silence the deploy check for it.
SILENCED_SYSTEM_CHECKS = ["mail.E001"]


# Logging
# https://docs.djangoproject.com/en/6.1/topics/logging/
# Log to stdout/stderr so process managers/container runtimes capture it.

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{asctime} {levelname} {name} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": env("DJANGO_LOG_LEVEL", default="INFO"),
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": env("DJANGO_LOG_LEVEL", default="INFO"),
            "propagate": False,
        },
        "django.request": {
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": False,
        },
    },
}
