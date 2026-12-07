"""
wellmind/settings.py : Configuration centrale du projet Django WellMind-Lab.

=== ÉTAT D'AVANCEMENT ===
[✅ FAIT] AUTH_USER_MODEL = 'comptes.CustomUser' — modèle utilisateur personnalisé actif.
[✅ FAIT] INSTALLED_APPS inclut 'comptes' et 'evaluations'.
[✅ FAIT] TEMPLATES configuré avec le dossier templates/ racine du projet.
[✅ FAIT] STATICFILES_DIRS et STATIC_URL configurés pour les fichiers CSS/JS.
[✅ FAIT] LOGIN_URL et LOGIN_REDIRECT_URL pointent vers les vues comptes/.
[✅ FAIT] BASE de données SQLite : db.sqlite3 (développement local uniquement).

[❌ RESTE À FAIRE] SECRET_KEY à externaliser dans une variable d'environnement pour la production.
[❌ RESTE À FAIRE] DEBUG à passer à False et ALLOWED_HOSTS à restreindre en production.
[❌ RESTE À FAIRE] DATABASES à remplacer par PostgreSQL si déploiement serveur.
"""
from pathlib import Path
import os

# Répertoire racine du projet
BASE_DIR = Path(__file__).resolve().parent.parent


SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'django-insecure-wellmind-lab-secret-key-m1-inasys-tp2',
)

DEBUG = os.environ.get('DJANGO_DEBUG', 'True') == 'True'

ALLOWED_HOSTS = ['127.0.0.1', 'localhost']

# Applications installées
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Applications locales du projet
    'comptes.apps.ComptesConfig',
    'evaluations.apps.EvaluationsConfig',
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

ROOT_URLCONF = 'wellmind.urls'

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
            ],
        },
    },
]

WSGI_APPLICATION = 'wellmind.wsgi.application'

# Base de données relationnelle SQLite pour le TP
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Modèle d'utilisateur personnalisé (conforme au diagramme UML)
AUTH_USER_MODEL = 'comptes.CustomUser'

# Algorithmes de hachage des mots de passe (PBKDF2-SHA256 par défaut avec sel aléatoire)
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.PBKDF2PasswordHasher',
    'django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher',
]

# Validation des mots de passe
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {'min_length': 8},
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Sécurisation des sessions et des cookies (protection XSS, CSRF et inactivité)
SESSION_COOKIE_HTTPONLY = True          # Inaccessible en JavaScript (anti-XSS)
SESSION_COOKIE_SAMESITE = 'Lax'         # Protection CSRF inter-sites
SESSION_COOKIE_AGE = 1800               # Déconnexion automatique après 30 min d'inactivité
SESSION_SAVE_EVERY_REQUEST = True       # Réinitialise le délai tant que l'utilisateur navigue
SESSION_EXPIRE_AT_BROWSER_CLOSE = True  # Session détruite à la fermeture du navigateur

CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = 'Lax'

# Cookies transmis uniquement en HTTPS dès que DEBUG=False
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG

# En-têtes HTTP de sécurité
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'

# Internationalisation
LANGUAGE_CODE = 'fr-fr'
TIME_ZONE = 'Europe/Paris'
USE_I18N = True
USE_TZ = True

# Fichiers statiques (CSS, JavaScript, Images)
STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']

# Type de champ d'ID par défaut
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Redirections après connexion et déconnexion
LOGIN_URL = 'comptes:connexion'
LOGIN_REDIRECT_URL = 'evaluations:questionnaire'
LOGOUT_REDIRECT_URL = 'comptes:connexion'
