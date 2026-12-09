import os
import threading
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'somos_core.settings')

_bootstrap_lock = threading.Lock()
_bootstrapped = False


def _ensure_database_ready():
    """Inicializa tablas y datos base automáticamente en despliegues serverless (Vercel)."""
    global _bootstrapped
    if _bootstrapped:
        return
    with _bootstrap_lock:
        if _bootstrapped:
            return
        try:
            from django.core.management import call_command
            from django.db import connection

            tables = connection.introspection.table_names()
            if 'marketplace_platformconfig' not in tables:
                call_command('migrate', interactive=False, verbosity=0)

            from marketplace.models import ProfessionalProfile
            if not ProfessionalProfile.objects.exists():
                call_command('seed_somos', verbosity=0)

            _bootstrapped = True
        except Exception as exc:
            print(f'[somos vercel bootstrap] {exc}')


_django_app = get_wsgi_application()


def application(environ, start_response):
    if os.environ.get('VERCEL') or os.environ.get('VERCEL_ENV'):
        _ensure_database_ready()
    return _django_app(environ, start_response)


# Alias esperado por Vercel Python Runtime
app = application
