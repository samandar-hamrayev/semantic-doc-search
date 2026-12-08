#!/bin/sh
# Container entrypoint: apply migrations before the web server starts, then run the command.
set -e

if [ "$1" = "gunicorn" ]; then
    python manage.py migrate --noinput
fi

exec "$@"
