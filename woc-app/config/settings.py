"""
Django settings for config project.

https://docs.djangoproject.com/en/5.2/topics/settings/
https://docs.djangoproject.com/en/5.2/ref/settings/
"""

import os
import sys
from datetime import timedelta
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv


def env_bool(name, default):
    value = os.environ.get(name)
    if value is None or value.strip() == '':
        return default
    return value.strip().lower() in ('1', 'true', 'yes', 'on')


def env_int(name, default):
    """Like env_bool: unset or empty (e.g. `NAME=` copied from .env.template) means default."""
    value = os.environ.get(name)
    if value is None or value.strip() == '':
        return default
    try:
        return int(value)
    except ValueError:
        raise ImproperlyConfigured(f'{name} must be a whole number, got {value!r}.') from None

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR.parent / '.env')


# Deployment checklist: https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/
# Verify with: python manage.py check --deploy

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = env_bool('DJANGO_DEBUG', False)

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY')
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured(
            'DJANGO_SECRET_KEY must be set when DJANGO_DEBUG is off.'
        )
    SECRET_KEY = 'django-insecure-local-development-only'

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get('DJANGO_ALLOWED_HOSTS', '').split(',')
    if host.strip()
]

# Railway sets RAILWAY_PUBLIC_DOMAIN (e.g. woc-production.up.railway.app)
RAILWAY_PUBLIC_DOMAIN = os.environ.get('RAILWAY_PUBLIC_DOMAIN')
if RAILWAY_PUBLIC_DOMAIN:
    ALLOWED_HOSTS.append(RAILWAY_PUBLIC_DOMAIN)

# Railway's deploy healthcheck calls the app over plain HTTP with this Host.
# RAILWAY_ENVIRONMENT_NAME is set on every Railway deployment.
ON_RAILWAY = bool(os.environ.get('RAILWAY_ENVIRONMENT_NAME'))
if ON_RAILWAY:
    ALLOWED_HOSTS.append('healthcheck.railway.app')

CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.environ.get('DJANGO_CSRF_TRUSTED_ORIGINS', '').split(',')
    if origin.strip()
]
if RAILWAY_PUBLIC_DOMAIN:
    CSRF_TRUSTED_ORIGINS.append(f'https://{RAILWAY_PUBLIC_DOMAIN}')

# HTTPS hardening, on by default whenever DEBUG is off. Railway (and most
# hosts) terminate TLS at a proxy that sets X-Forwarded-Proto, so trust it
# to tell Django the original request was HTTPS. Each setting can be turned
# off with its env var, e.g. for running the production image over plain
# HTTP on localhost.
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
# The test client speaks plain HTTP, so never redirect under `manage.py test`.
TESTING = sys.argv[1:2] == ['test']
SECURE_SSL_REDIRECT = env_bool('DJANGO_SECURE_SSL_REDIRECT', not DEBUG and not TESTING)
# Healthchecks arrive over plain HTTP and need a 200, not a redirect.
SECURE_REDIRECT_EXEMPT = [r'^healthz/$']
SESSION_COOKIE_SECURE = env_bool('DJANGO_SECURE_COOKIES', not DEBUG)
CSRF_COOKIE_SECURE = SESSION_COOKIE_SECURE
# Start HSTS small; raise to 31536000 (1 year) once HTTPS is confirmed stable.
SECURE_HSTS_SECONDS = env_int('DJANGO_SECURE_HSTS_SECONDS', 0 if DEBUG else 3600)
# includeSubDomains/preload are deliberately off: the site lives on a shared
# host domain whose subdomains we don't control, and preload is hard to undo.
SILENCED_SYSTEM_CHECKS = ['security.W005', 'security.W021']

BREAKINGPOINT_BASE_URL = os.environ.get(
    'BREAKINGPOINT_BASE_URL',
    'https://dfpiiufxcciujugzjvgx.supabase.co/rest/v1',
)
BREAKINGPOINT_API_KEY = os.environ.get('BREAKINGPOINT_API_KEY')
BREAKINGPOINT_ACCESS_TOKEN = os.environ.get('BREAKINGPOINT_ACCESS_TOKEN')

UNDERDOG_BASE_URL = os.environ.get(
    'UNDERDOG_BASE_URL',
    'https://api.underdogfantasy.com',
)
UNDERDOG_STATE_CONFIG_ID = os.environ.get(
    'UNDERDOG_STATE_CONFIG_ID',
    '8176bf5b-d026-4be0-b6b8-02f1f101a8c6',
)


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'tailwind',
    'theme',
    'src.apps.SrcConfig',
    'axes',
]

if DEBUG:
    INSTALLED_APPS.append('django_browser_reload')

TAILWIND_APP_NAME = 'theme'
INTERNAL_IPS = ["127.0.0.1"]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    # Must stay last: it turns failed-login lockouts into the lockout page.
    'axes.middleware.AxesMiddleware',
]

if DEBUG:
    MIDDLEWARE.append('django_browser_reload.middleware.BrowserReloadMiddleware')

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'dashboard'
LOGOUT_REDIRECT_URL = 'dashboard'

# Login lockout (django-axes). AxesStandaloneBackend must come first so it
# can refuse locked-out credentials before ModelBackend checks the password.
AUTHENTICATION_BACKENDS = [
    'axes.backends.AxesStandaloneBackend',
    'django.contrib.auth.backends.ModelBackend',
]
AXES_FAILURE_LIMIT = env_int('AXES_FAILURE_LIMIT', 5)
AXES_COOLOFF_TIME = timedelta(minutes=env_int('AXES_COOLOFF_MINUTES', 15))
# Lock a username only from the IP that keeps failing, so a stranger
# guessing passwords can't lock real staff out from their own network.
AXES_LOCKOUT_PARAMETERS = [['username', 'ip_address']]
AXES_RESET_ON_SUCCESS = True
AXES_LOCKOUT_TEMPLATE = 'lockout.html'
AXES_ENABLE_RETRY_AFTER_HEADER = True
AXES_CLIENT_IP_CALLABLE = 'config.client_ip.client_ip'
# Behind Railway's proxy REMOTE_ADDR is the proxy, not the visitor; the
# proxy appends the real client address to X-Forwarded-For. Only trust that
# header when a proxy is known to set it, or anyone could forge their IP.
TRUST_X_FORWARDED_FOR = env_bool('DJANGO_TRUST_X_FORWARDED_FOR', ON_RAILWAY)


# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('POSTGRES_DB', 'woc'),
        'USER': os.environ.get('POSTGRES_USER', 'woc'),
        'PASSWORD': os.environ.get('POSTGRES_PASSWORD', ''),
        'HOST': os.environ.get('POSTGRES_HOST', 'localhost'),
        'PORT': os.environ.get('POSTGRES_PORT', '5432'),
    }
}


# Password validation
# https://docs.djangoproject.com/en/5.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.2/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.2/howto/static-files/

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
    },
}
