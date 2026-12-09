"""
Configuración de producción y desarrollo para Somos Multiespacio Curicó.
Optimizada para Vercel (Fluid Compute + CDN estático + Neon Postgres / fallback /tmp)
y compatible con desarrollo local, Render, Railway y VPS.
"""
import os
import tempfile
from pathlib import Path
import django

BASE_DIR = Path(__file__).resolve().parent.parent
IS_VERCEL = bool(os.environ.get('VERCEL') or os.environ.get('VERCEL_ENV'))

# Carga opcional de archivo .env si python-dotenv está instalado
try:
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR / '.env')
except ImportError:
    pass

SECRET_KEY = os.environ.get(
    'SECRET_KEY',
    'django-insecure-somos-curico-dev-key-cambiar-en-produccion-2026'
)

default_debug = 'False' if IS_VERCEL else 'True'
DEBUG = os.environ.get('DEBUG', default_debug).lower() in ('1', 'true', 'yes')

raw_hosts = os.environ.get(
    'ALLOWED_HOSTS',
    'localhost,127.0.0.1,.vercel.app,.onrender.com,.up.railway.app'
)
ALLOWED_HOSTS = [h.strip() for h in raw_hosts.split(',') if h.strip()]

for auto_host in (
    os.environ.get('VERCEL_URL', ''),
    os.environ.get('VERCEL_PROJECT_PRODUCTION_URL', ''),
    os.environ.get('RENDER_EXTERNAL_HOSTNAME', ''),
    os.environ.get('RAILWAY_PUBLIC_DOMAIN', ''),
):
    clean_host = auto_host.replace('https://', '').replace('http://', '').strip('/')
    if clean_host and clean_host not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(clean_host)

raw_origins = os.environ.get(
    'CSRF_TRUSTED_ORIGINS',
    'https://*.vercel.app,https://*.onrender.com,https://*.up.railway.app'
)
if django.VERSION >= (4, 0):
    CSRF_TRUSTED_ORIGINS = [o.strip() for o in raw_origins.split(',') if o.strip()]
    for auto_host in (
        os.environ.get('VERCEL_URL', ''),
        os.environ.get('VERCEL_PROJECT_PRODUCTION_URL', ''),
        os.environ.get('RENDER_EXTERNAL_HOSTNAME', ''),
        os.environ.get('RAILWAY_PUBLIC_DOMAIN', ''),
    ):
        clean_host = auto_host.replace('https://', '').replace('http://', '').strip('/')
        origin = f'https://{clean_host}' if clean_host else ''
        if origin and origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(origin)
else:
    CSRF_TRUSTED_ORIGINS = [
        o.strip().replace('https://', '').replace('http://', '')
        for o in raw_origins.split(',')
        if o.strip()
    ]

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'marketplace',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# WhiteNoise para estáticos (en Vercel CDN sirve STATIC_ROOT directamente con StaticFilesStorage)
try:
    import whitenoise  # noqa: F401
    MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')
    if not IS_VERCEL:
        STATICFILES_STORAGE = 'whitenoise.storage.CompressedStaticFilesStorage'
except ImportError:
    pass

ROOT_URLCONF = 'somos_core.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'marketplace.context_processors.somos_context',
            ],
        },
    },
]

# WSGI como entrypoint único (evita que Vercel priorice ASGI para vistas ORM síncronas)
WSGI_APPLICATION = 'somos_core.wsgi.application'

# Base de datos: Neon/Postgres (DATABASE_URL o POSTGRES_URL en Vercel Marketplace),
# /tmp SQLite si corre en Vercel sin DB externa aún, o db.sqlite3 en local.
DATABASE_URL = os.environ.get('DATABASE_URL') or os.environ.get('POSTGRES_URL') or ''
if DATABASE_URL:
    try:
        import dj_database_url
        DATABASES = {
            'default': dj_database_url.parse(
                DATABASE_URL,
                conn_max_age=0 if IS_VERCEL else 600,
                ssl_require=IS_VERCEL or not DEBUG,
            )
        }
    except ImportError:
        DATABASES = {
            'default': {
                'ENGINE': 'django.db.backends.sqlite3',
                'NAME': Path(tempfile.gettempdir()) / 'somos_db.sqlite3' if IS_VERCEL else BASE_DIR / 'db.sqlite3',
            }
        }
else:
    sqlite_path = Path(tempfile.gettempdir()) / 'somos_db.sqlite3' if IS_VERCEL else BASE_DIR / 'db.sqlite3'
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': sqlite_path,
        }
    }

# En Vercel sin Postgres externo, las cookies firmadas mantienen sesión y carrito entre instancias serverless
if IS_VERCEL and not DATABASE_URL:
    SESSION_ENGINE = 'django.contrib.sessions.backends.signed_cookies'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 6}},
]

LANGUAGE_CODE = 'es-cl'
TIME_ZONE = 'America/Santiago'
USE_I18N = True
USE_L10N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = '/media/'
MEDIA_ROOT = Path(tempfile.gettempdir()) / 'somos_media' if IS_VERCEL else BASE_DIR / 'media'

LOGIN_URL = '/ingresar/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Endurecimiento automático de seguridad cuando DEBUG=False (dominio HTTPS en producción)
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT = (
        False
        if IS_VERCEL
        else os.environ.get('SECURE_SSL_REDIRECT', 'True').lower() in ('1', 'true', 'yes')
    )
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'
