"""
Production settings for futsal_scores project.

Loaded via DJANGO_SETTINGS_MODULE=futsal_scores.settings.production.

All security-sensitive values must be supplied via environment variables
(see env.example). This module fails loudly if required variables are
missing rather than falling back to insecure defaults.
"""

from .base import *  # noqa: F401,F403
from .base import env

DEBUG = False

# SECRET_KEY and ALLOWED_HOSTS are required in production: no insecure fallback.
SECRET_KEY = env('DJANGO_SECRET_KEY')
ALLOWED_HOSTS = env.list('DJANGO_ALLOWED_HOSTS')


# Security hardening
# https://docs.djangoproject.com/en/6.1/topics/security/

SECURE_SSL_REDIRECT = env.bool('DJANGO_SECURE_SSL_REDIRECT', default=True)
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = env.int('DJANGO_SECURE_HSTS_SECONDS', default=60 * 60 * 24 * 30)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
X_FRAME_OPTIONS = 'DENY'

CSRF_TRUSTED_ORIGINS = env.list('DJANGO_CSRF_TRUSTED_ORIGINS', default=[])

# Respect the X-Forwarded-Proto header set by most reverse proxies/load balancers.
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
