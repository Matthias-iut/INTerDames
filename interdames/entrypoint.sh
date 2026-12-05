#!/bin/sh
set -e
python manage.py migrate --noinput
python manage.py collectstatic --noinput


python manage.py shell -c "
from django.contrib.auth.models import User
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin@exemple.fr', 'projetinfo2a')
    print('compteadmin créé')
else:
    print('le compte admin existe déjà')
"
exec gunicorn interdames.asgi:application -k uvicorn_worker.UvicornWorker --bind 0.0.0.0:8000 --workers 2