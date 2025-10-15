from pathlib import Path
from datetime import timedelta
import environ

import certifi

# Specify the CA certificate bundle path
REQUESTS_CA_BUNDLE = certifi.where()


env = environ.Env()
environ.Env.read_env()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/4.2/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'django-insecure-&nn3b%%#k*w9xq*a9r9-t4v1r2c$$9zb-(kzu%3^fn-z^umjet'

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = env.bool('DEBUG',False)

CORS_ORIGIN_ALLOW_ALL = True

ALLOWED_HOSTS = ['backend.techuru.in','whatsapp.techuru.in','admin.techuru.in','localhost','127.0.0.1','whatshub.techuru.in','demo.techuru.in', 'demo-backend.techuru.in','whatshub-trumsy.vercel.app','whatshub.vercel.app', 'backend', 'api11.convoboost.in', '10.0.0.9']

CSRF_TRUSTED_ORIGINS = ['https://backend.techuru.in','https://whatsapp.techuru.in','https://admin.techuru.in','http://localhost','https://localhost','https://whatshub.techuru.in','https://demo-backend.techuru.in','https://demo.techuru.in', 'https://whatshub-trumsy.vercel.app','https://whatshub.vercel.app', 'https://api11.convoboost.in']


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'healthcheck',
    "whatsapp",
    'users',
    'team',
]

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ]
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(days=1),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
}

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'whatsapp_chat_viewer_backend.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'whatsapp_chat_viewer_backend.wsgi.application'


# Database
# https://docs.djangoproject.com/en/4.2/ref/settings/#databases

DATABASES = {
  'default': {
    'ENGINE': 'django.db.backends.postgresql',
    'NAME': env('DB_NAME'),
    'HOST': env('DB_HOST'),
    'PORT': env('DB_PORT'),
    'USER': env('DB_USER'),
    'PASSWORD': env('DB_PASSWORD')
  }
}


# Password validation
# https://docs.djangoproject.com/en/4.2/ref/settings/#auth-password-validators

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
# https://docs.djangoproject.com/en/4.2/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'Asia/Kolkata'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/4.2/howto/static-files/

STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR/'static']
STATIC_ROOT = BASE_DIR/ 'staticfiles'

# Default primary key field type
# https://docs.djangoproject.com/en/4.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

S3_TMP_BUCKET_REGION = env('S3_TMP_BUCKET_REGION')
S3_TMP_BUCKET_NAME = env('S3_TMP_BUCKET_NAME')
S3_TMP_BUCKET_ACCESS_KEY = env('S3_TMP_BUCKET_ACCESS_KEY')
S3_TMP_BUCKET_SECRET_KEY= env('S3_TMP_BUCKET_SECRET_KEY')

# WHATSAPP WEBJS ENV Variables
WHATSAPP_API_BASE_URL= env('WHATSAPP_API_BASE_URL')
WHATSAPP_API_KEY= env('WHATSAPP_API_KEY')
WHATSAPP_MSG_SYNC_LIMIT = env('WHATSAPP_MSG_SYNC_LIMIT')


# Amazon SES SMTP configuration
EMAIL_USE_TLS = True
EMAIL_PORT = 587
EMAIL_HOST = 'email-smtp.ap-south-1.amazonaws.com'
EMAIL_HOST_USER = 'AKIA3JRIHRWPXGFKPKWL'
EMAIL_HOST_PASSWORD = 'BOCkbWigUVcz/pKS4g4KaYDXNf4nO+9qFkCeq3GqSdDT'
DEFAULT_FROM_EMAIL = 'sujit@techuru.in'
SERVER_EMAIL = 'sujit@techuru.in'

ADMINS = [
    ('Sujit Patel', 'sujit@techuru.in'),
]

# Celery Configuration
CELERY_BROKER_URL = env('CELERY_BROKER_URL', default='redis://localhost:6379/0')
CELERY_RESULT_BACKEND = env('CELERY_RESULT_BACKEND', default='redis://localhost:6379/0')
CELERY_ACCEPT_CONTENT = ['application/json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60  # 30 minutes

# Django Cache Configuration (for locking mechanism)
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': env('REDIS_CACHE_URL', default='redis://localhost:6379/1'),
    }
}

MESSAGE_TYPES_TO_BE_SKIPPED=["notification_template", "e2e_notification", "gp2"]
CHAT_IDS_TO_BE_SKIPPED = ["status@broadcast"]