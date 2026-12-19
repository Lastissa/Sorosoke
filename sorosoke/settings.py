import os
from pathlib import Path

from dotenv import load_dotenv

# Project root, the folder that holds manage.py.
BASE_DIR = Path(__file__).resolve().parent.parent

# Read secrets and machine specific values from the .env file, which is never committed.
load_dotenv(BASE_DIR / '.env')

# The app refuses to start without a secret key, so a missing value is never silent.
if 'DJANGO_SECRET_KEY' not in os.environ:
    raise RuntimeError('DJANGO_SECRET_KEY is not set')

SECRET_KEY = os.environ['DJANGO_SECRET_KEY']

# Debug is off unless .env turns it on, so production is safe by default.
DEBUG = os.environ.get('DJANGO_DEBUG', 'False').lower() in {'1', 'true', 'yes', 'on'}

# Comma separated hosts from .env. The first one is the canonical domain used in links.
ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')
    if host.strip()
]

# CSRF requires complete origins (scheme + host), unlike ALLOWED_HOSTS.  Local
# development remains HTTP; every public host is trusted only over HTTPS.
_LOCAL_CSRF_HOSTS = {'localhost', '127.0.0.1', '[::1]'}


def _csrf_origin_for_host(host):
    """Build an origin while allowing local hosts to keep their HTTP ports."""
    hostname = host.partition(']')[0] + ']' if host.startswith('[') else host.partition(':')[0]
    scheme = 'http' if hostname in _LOCAL_CSRF_HOSTS else 'https'
    origin_host = f'*{host}' if host.startswith('.') else host
    return f'{scheme}://{origin_host}'


CSRF_TRUSTED_ORIGINS = [
    _csrf_origin_for_host(host)
    for host in ALLOWED_HOSTS
    if host != '*'
]

# Return a useful, branded response when the CSRF middleware rejects a form.
CSRF_FAILURE_VIEW = 'sorosoke.views.csrf_failure'


INSTALLED_APPS = [
    # Daphne must come first so runserver uses ASGI and Channels works.
    'daphne',
    'channels',
    'django.contrib.admin',
    # Kept even with a custom user model, because admin and permissions need it.
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Project apps. See DOCS/DATA.MD for what each one owns.
    'accounts',
    'agencies',
    'reports',
    'notifications',
    '_',
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'sorosoke.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        # Project wide templates such as base.html and partials.
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                # Head tag values used by templates/base.html.
                'sorosoke.context_processors.site_context',
                # Contact details, social links and categories for every page.
                'SERVICE_INTERNAL.config.custom_context_processors',
            ],
        },
    },
]

WSGI_APPLICATION = 'sorosoke.wsgi.application'
ASGI_APPLICATION = 'sorosoke.asgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Our own user model with email login. Must be set before the first migration.
AUTH_USER_MODEL = 'accounts.User'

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

LANGUAGE_CODE = 'en-us'

# Times are stored in UTC and shown in Kwara State time.
TIME_ZONE = 'Africa/Lagos'

USE_I18N = True

USE_TZ = True

STATIC_URL = 'static/'
# Where collectstatic gathers files for production.
STATIC_ROOT = BASE_DIR / 'staticfiles'
# Project wide static files such as css, js, fonts and the icon sprite.
STATICFILES_DIRS = [BASE_DIR / 'static']

# Uploaded report photos.
MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Emails print to the console until a real mail service is chosen.
MAILERS = {
    'default': {
        'BACKEND': 'django.core.mail.backends.console.EmailBackend',
    },
}

# Business rules read from settings, so they can change without editing code.
# Most reports one citizen may send in a day.
REPORTS_PER_DAY_LIMIT = 5

# Demo mode follows DEBUG: on for local work, off in production.
DEMO_MODE = DEBUG

# Time an agency has to respond to a routed report.
# Production uses the fixed 48 hours. Demo mode uses 1 minute so the reminder and
# escalation can be shown live.
DEFAULT_RESPONSE_DEADLINE_HOURS = 48
DEMO_RESPONSE_DEADLINE_MINUTES = 1

# How long emailed links stay valid.
SECURE_LINK_LIFETIME_DAYS = 7
CLAIM_LINK_LIFETIME_HOURS = 24

# Below this confidence the AI asks the citizen or a moderator instead of guessing.
TRIAGE_CONFIDENCE_THRESHOLD = 0.70

# Reports of the same category closer than this are treated as duplicates.
DUPLICATE_RADIUS_METRES = 50

# OpenRouter triage settings. The key and model names stay in the environment.
OPENROUTER_API_KEY = os.environ.get('OPENROUTER_API_KEY', '')
OPENROUTER_URL = 'https://openrouter.ai/api/v1/chat/completions'
TRIAGE_MODEL = os.environ.get('TRIAGE_MODEL', 'google/gemma-4-31b-it:free')
TRIAGE_BACKUP_MODEL = os.environ.get(
    'TRIAGE_BACKUP_MODEL',
    'nvidia/nemotron-3.5-super-vl:free',
)
TRIAGE_TIMEOUT_SECONDS = 20
TRIAGE_FORCE_FALLBACK = os.environ.get('TRIAGE_FORCE_FALLBACK', '0') == '1'

# Used by the shared head tags in templates/base.html.
SITE_NAME = 'SOROSOKE'
SITE_URL = os.environ.get('SITE_URL', 'http://localhost:8000').rstrip('/')
SITE_DESCRIPTION = (
    'Report a bad road, blocked drain or dump site in Kwara. '
    'We send it to the right office and keep checking until it is fixed.'
)
SITE_KEYWORDS = (
    'Kwara, Ilorin, report a problem, pothole, blocked drainage, '
    'dump site, street light, public service, SOROSOKE'
)
CONTACT_EMAIL = os.environ.get('CONTACT_EMAIL', 'hello@sorosoke.ng')

RESEND_API_KEY = os.getenv('RESEND_API_KEY') or os.getenv('resend_api_key', '')
if DEBUG:
    RESEND_FROM_EMAIL = os.environ.get('RESEND_FROM_EMAIL', 'noreply@resend.dev')
else:
    RESEND_FROM_EMAIL = os.environ.get('RESEND_FROM_EMAIL', "noreply@abureport.com.ng")
RESEND_DEBUG_RECEIVER = os.environ.get('RESEND_DEBUG_RECEIVER', 'lastissa11@gmail.com')

SY_SECRET = os.getenv('SY_SECRET')
