#!/usr/bin/env bash
# Render build script — runs during each deployment
set -o errexit

pip install -r requirements.txt

python manage.py collectstatic --no-input
python manage.py migrate

# Create superuser if it doesn't already exist (safe to re-run)
python manage.py createsuperuser --noinput || true
