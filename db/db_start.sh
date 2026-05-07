#!/bin/sh
set -e

# czekaj na postgres (możesz użyć psql lub prostego loopa)
until pg_isready -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER"; do
  echo "Waiting for postgres..."
  sleep 1
done

python /app/db/migrate.py
python -m bot.main