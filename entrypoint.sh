#!/bin/bash
set -e

echo "Waiting for MySQL..."
until python -c "
import os, MySQLdb
MySQLdb.connect(host=os.environ['DB_HOST'], port=int(os.environ['DB_PORT']),
                user=os.environ['DB_USER'], passwd=os.environ['DB_PASSWORD'])
" 2>/dev/null; do
    sleep 1
done
echo "MySQL is ready."

python manage.py migrate --noinput
python manage.py load_sample_data

exec "$@"
