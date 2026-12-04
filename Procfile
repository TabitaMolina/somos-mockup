web: python manage.py migrate --noinput && python manage.py seed_somos && gunicorn somos_core.wsgi --bind 0.0.0.0:$PORT --workers 3 --log-file -
