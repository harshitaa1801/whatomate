./manage.py makemigrations

./manage.py migrate

./manage.py collectstatic --noinput

gunicorn whatsapp_chat_viewer_backend.wsgi --bind 0.0.0.0:8000 --workers 4 --threads 4 --log-level info 