"""
Development settings for futsal_scores project.

Loaded via DJANGO_SETTINGS_MODULE=futsal_scores.settings.development.
Not suitable for production use.
"""

from .base import *  # noqa: F401,F403
from .base import env

DEBUG = env.bool('DJANGO_DEBUG', default=True)

# Allow any host when running locally.
ALLOWED_HOSTS = env.list('DJANGO_ALLOWED_HOSTS', default=['localhost', '127.0.0.1'])

# Verbose errors are fine locally; no extra security hardening required.
