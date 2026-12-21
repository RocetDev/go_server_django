"""
Настройки Django-проекта (backend игры "Го").

Все кастомные параметры берутся из переменных окружения, чтобы
один и тот же код работал и в docker-compose, и локально.
"""
from pathlib import Path
import datetime
import os

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get(
    'SECRET_KEY', 'django-insecure-dev-key-change-me-in-production'
)
DEBUG = os.environ.get('DEBUG', '1') == '1'
ALLOWED_HOSTS = os.environ.get('ALLOWED_HOSTS', '*').split(',')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # сторонние
    'corsheaders',   # CORS: фронтенд и API на разных контейнерах/портах
    'rest_framework',
    # наше приложение
    'goapp',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',  # CORS-заголовки (до CommonMiddleware)
    # whitenoise раздаёт статику админки и DRF без nginx
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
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

# ---------------------------------------------------------------------------
# База данных.
# Если POSTGRES_HOST не задан (локальная разработка без docker) — используем
# sqlite, чтобы проект запускался "из коробки". В docker-compose переменные
# заданы, поэтому контейнер всегда ходит в PostgreSQL.
# ---------------------------------------------------------------------------
if os.environ.get('POSTGRES_HOST'):
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': os.environ.get('POSTGRES_DB', 'go'),
            'USER': os.environ.get('POSTGRES_USER', 'go'),
            'PASSWORD': os.environ.get('POSTGRES_PASSWORD', 'go'),
            'HOST': os.environ['POSTGRES_HOST'],
            'PORT': os.environ.get('POSTGRES_PORT', '5432'),
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
]

LANGUAGE_CODE = 'ru'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
# после сборки Vue-фронтенда его dist/ копируется сюда и раздаётся whitenoise
STATICFILES_DIRS = [BASE_DIR / 'static'] if (BASE_DIR / 'static').exists() else []
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'
        if not DEBUG
        else 'django.contrib.staticfiles.storage.StaticFilesStorage'
    },
}

MEDIA_URL = 'media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Сколько последних сообщений хранит/отдаёт общий чат (настраиваемый параметр)
CHAT_HISTORY_LIMIT = 500


CSRF_TRUSTED_ORIGINS = [
    o.strip() for o in os.environ.get('CSRF_TRUSTED_ORIGINS', '').split(',')
    if o.strip()
]
try:
    import socket
    _s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    _s.connect(('8.8.8.8', 80))  # пакет не отправляется, только узнаём свой IP
    _lan_ip = _s.getsockname()[0]
    _s.close()
    # 8080 — фронтенд через nginx в docker, 8000 — runserver без docker
    CSRF_TRUSTED_ORIGINS += [f'http://{_lan_ip}:8080', f'http://{_lan_ip}:8000']
except OSError:
    CSRF_TRUSTED_ORIGINS = [
        'http://localhost:8080', 'http://127.0.0.1:8080',   # фронтенд
        'http://localhost:8000', 'http://127.0.0.1:8000',   # API и админка
    ]

# ---------------------------------------------------------------------------
# CORS: фронтенд и backend — разные контейнеры (nginx на 8080, API на 8000),
# браузер ходит в них напрямую, поэтому нужны CORS-заголовки. Для учебного
# проекта разрешаем любые источники; в продакшене список стоит сузить.
# ---------------------------------------------------------------------------
CORS_ALLOW_ALL_ORIGINS = True

# --- Django REST Framework ---------------------------------------------------
REST_FRAMEWORK = {
    # аутентификация только по JWT
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    # права задаются явно в каждой вьюхе (нужны уровни гость/юзер/админ)
    'DEFAULT_PERMISSION_CLASSES': ('rest_framework.permissions.AllowAny',),
}

# --- JWT (SimpleJWT) ----------------------------------------------------------
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': datetime.timedelta(hours=1),
    'REFRESH_TOKEN_LIFETIME': datetime.timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
}
