"""
Django settings for german_automotores project.
Configured for Germán Automotores - Catálogo Digital de Autos Usados.
Supports Supabase PostgreSQL with local SQLite fallback.
"""

from pathlib import Path
import os
import sys
from dotenv import load_dotenv

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Cargar variables de entorno desde .env
load_dotenv(BASE_DIR / '.env')

# Incluir carpeta apps en el sys.path
sys.path.insert(0, str(BASE_DIR / 'apps'))

from django.core.exceptions import ImproperlyConfigured


def env_bool(name, default=False):
    return os.getenv(name, str(default)).strip().lower() in ('true', '1', 't', 'yes')


def env_list(name, default=''):
    return [item.strip() for item in os.getenv(name, default).split(',') if item.strip()]


# Se esta corriendo la suite de tests (python manage.py test)?
TESTING = len(sys.argv) > 1 and sys.argv[1] == 'test'

# SECURITY WARNING: don't run with debug turned on in production!
# Por seguridad, DEBUG queda apagado salvo que el .env diga lo contrario.
DEBUG = env_bool('DEBUG', False)

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.getenv('SECRET_KEY', '').strip()
if not SECRET_KEY:
    if DEBUG or TESTING:
        SECRET_KEY = 'django-insecure-solo-para-desarrollo-local'
    else:
        raise ImproperlyConfigured(
            'Falta SECRET_KEY. Definila como variable de entorno en el servidor de produccion.'
        )

ALLOWED_HOSTS = env_list('ALLOWED_HOSTS', 'localhost,127.0.0.1' if DEBUG else '')

# Render agrega este hostname automaticamente; lo sumamos si existe.
RENDER_EXTERNAL_HOSTNAME = os.getenv('RENDER_EXTERNAL_HOSTNAME')
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

# Vercel define estas variables en cada deploy (produccion, previews y ramas).
ON_VERCEL = bool(os.getenv('VERCEL'))
for vercel_var in ('VERCEL_URL', 'VERCEL_BRANCH_URL', 'VERCEL_PROJECT_PRODUCTION_URL'):
    vercel_host = os.getenv(vercel_var, '').strip()
    if vercel_host and vercel_host not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(vercel_host)

# Origenes confiables para formularios POST (necesario con HTTPS en Django 4+).
# Si no se definen, se derivan de ALLOWED_HOSTS.
CSRF_TRUSTED_ORIGINS = env_list('CSRF_TRUSTED_ORIGINS') or [
    f'https://{host.lstrip(".")}' for host in ALLOWED_HOSTS
    if host != '*' and host not in ('localhost', '127.0.0.1')
]

# Endurecimiento para produccion (HTTPS detras del proxy del hosting).
if not DEBUG and not TESTING:
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
    SECURE_SSL_REDIRECT = env_bool('SECURE_SSL_REDIRECT', True)
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = int(os.getenv('SECURE_HSTS_SECONDS', '3600'))
    SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'

# Application definition
INSTALLED_APPS = [
    'apps.core.apps.GermanAdminConfig',  # admin con panel de inicio propio
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',
    'django.contrib.sitemaps',

    # Third party apps
    'django_filters',

    # Local apps
    'apps.core.apps.CoreConfig',
    'apps.vehicles.apps.VehiclesConfig',
    'apps.inquiries.apps.InquiriesConfig',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'apps.core.middleware.DemoNoIndexMiddleware',
]

ROOT_URLCONF = 'german_automotores.urls'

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
                'apps.core.context_processors.dealership_info',
            ],
        },
    },
]

WSGI_APPLICATION = 'german_automotores.wsgi.application'
ASGI_APPLICATION = 'german_automotores.asgi.application'

# Database Configuration
# Integra Supabase PostgreSQL mediante DATABASE_URL.
# Si DATABASE_URL esta vacio, utiliza SQLite como fallback local de desarrollo.
DATABASE_URL = os.getenv('DATABASE_URL', '').strip()

# Los tests nunca tocan la base real de Supabase: usan SQLite en memoria.
if TESTING:
    DATABASE_URL = ''

if DATABASE_URL:
    try:
        import dj_database_url
        DATABASES = {
            'default': dj_database_url.config(
                default=DATABASE_URL,
                # En Vercel (serverless) cada instancia vive poco: conexiones cortas.
                conn_max_age=int(os.getenv('DB_CONN_MAX_AGE', '0' if ON_VERCEL else '600')),
                conn_health_checks=True,
            )
        }
        # Supabase requiere conexion SSL
        if 'postgresql' in DATABASES['default']['ENGINE']:
            DATABASES['default'].setdefault('OPTIONS', {})
            DATABASES['default']['OPTIONS']['sslmode'] = 'require'
            # El pooler de Supabase en modo Transaction (puerto 6543) no soporta
            # cursores del lado del servidor ni sentencias preparadas.
            if str(DATABASES['default'].get('PORT')) == '6543':
                DATABASES['default']['DISABLE_SERVER_SIDE_CURSORS'] = True
                DATABASES['default']['OPTIONS']['prepare_threshold'] = None
    except Exception as e:
        # Nunca caer en SQLite en silencio: en produccion eso perderia datos.
        raise ImproperlyConfigured(
            f'DATABASE_URL invalida ({e}). Revisá que la contraseña no tenga corchetes '
            'ni caracteres especiales sin codificar.'
        ) from None
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

# Password validation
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
LANGUAGE_CODE = 'es-ar'
TIME_ZONE = 'America/Argentina/Cordoba'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

# WhiteNoise Storage para archivos estáticos optimizados en producción
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# En tests no hay collectstatic, asi que se usa el storage simple (sin manifest).
if TESTING:
    STORAGES['staticfiles'] = {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'}

# Media files (Vehicle uploads)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Storage externo para fotos (Supabase Storage u otro compatible con S3).
# En produccion el disco del servidor se borra en cada deploy, asi que las fotos
# subidas desde el admin tienen que ir a un bucket. Se activa definiendo STORAGE_BUCKET.
STORAGE_BUCKET = os.getenv('STORAGE_BUCKET', '').strip()
if STORAGE_BUCKET and not TESTING:
    STORAGES['default'] = {
        'BACKEND': 'storages.backends.s3.S3Storage',
        'OPTIONS': {
            'bucket_name': STORAGE_BUCKET,
            'endpoint_url': os.getenv('STORAGE_ENDPOINT_URL'),
            'access_key': os.getenv('STORAGE_ACCESS_KEY'),
            'secret_key': os.getenv('STORAGE_SECRET_KEY'),
            'region_name': os.getenv('STORAGE_REGION', 'us-east-1'),
            # Dominio publico del bucket, sin https://
            # Supabase: <proyecto>.supabase.co/storage/v1/object/public/<bucket>
            'custom_domain': os.getenv('STORAGE_PUBLIC_DOMAIN') or None,
            'querystring_auth': False,
            'file_overwrite': False,
            'default_acl': None,
            # Supabase exige rutas tipo <endpoint>/<bucket>/<archivo> y firma v4
            'addressing_style': 'path',
            'signature_version': 's3v4',
            # Las fotos no cambian: el navegador puede guardarlas un año
            'object_parameters': {'CacheControl': 'public, max-age=31536000, immutable'},
        },
    }
elif not DEBUG and not TESTING:
    # Va a stderr: Vercel lee stdout como JSON al inspeccionar los settings.
    print('[German Automotores] AVISO: sin STORAGE_BUCKET las fotos subidas se guardan '
          'en el disco del servidor y se pierden en cada deploy.', file=sys.stderr)

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Concesionaria Metadata
DEALERSHIP_NAME = os.getenv('DEALERSHIP_NAME', 'Germán Automotores')
DEALERSHIP_CITY = os.getenv('DEALERSHIP_CITY', 'Río Cuarto, Córdoba')
# Datos de la agencia: vacios hasta que la concesionaria los confirme (no se inventan)
DEALERSHIP_ADDRESS = os.getenv('DEALERSHIP_ADDRESS', '').strip()
if not DEALERSHIP_ADDRESS or 'Principal 1234' in DEALERSHIP_ADDRESS:  # vacia o la de ejemplo vieja
    DEALERSHIP_ADDRESS = 'Ing. Manuel Pizarro 234, Río Cuarto, Córdoba'
DEALERSHIP_STREET = os.getenv('DEALERSHIP_STREET', '').strip() or DEALERSHIP_ADDRESS.split(',')[0].strip()
DEALERSHIP_POSTAL_CODE = os.getenv('DEALERSHIP_POSTAL_CODE', 'X5802').strip()
# Lo que se busca en Google Maps: con el nombre cae directo en la ficha de la agencia
DEALERSHIP_MAPS_QUERY = os.getenv('DEALERSHIP_MAPS_QUERY', '').strip() or f"German Automotores, {DEALERSHIP_ADDRESS}"
# Coordenadas de la agencia (para Google y el mapa)
DEALERSHIP_GEO = os.getenv('DEALERSHIP_GEO', '-33.14996,-64.35977').strip()
DEALERSHIP_WHATSAPP = os.getenv('DEALERSHIP_WHATSAPP', '5493584156833')
DEALERSHIP_CURRENCY = os.getenv('DEALERSHIP_CURRENCY', 'ARS')
DEALERSHIP_CURRENCY_SYMBOL = os.getenv('DEALERSHIP_CURRENCY_SYMBOL', '$')
DEALERSHIP_ADVISOR_NAME = os.getenv('DEALERSHIP_ADVISOR_NAME', '').strip()
DEALERSHIP_HOURS = os.getenv('DEALERSHIP_HOURS', '').strip() or 'Lunes a viernes de 9 a 13 y de 16 a 20. Sábados de 9 a 13'
DEALERSHIP_EMAIL = os.getenv('DEALERSHIP_EMAIL', '').strip()
# Mismo horario, por día, para la tabla de Contacto y el aviso "Abierto ahora" (ver apps/core/hours.py).
# Si cambiás DEALERSHIP_HOURS, cambiá también este.
DEALERSHIP_SCHEDULE = os.getenv('DEALERSHIP_SCHEDULE', '').strip() or '1-5 09:00-13:00 16:00-20:00; 6 09:00-13:00'

# Modo demostracion: franja visible, sin indexar en buscadores y datos marcados
# como de ejemplo. Se apaga con DEMO_MODE=False cuando la agencia lo adopte.
DEMO_MODE = env_bool('DEMO_MODE', True)
