#!/bin/bash
# wait-for-it.sh

set -e

host=$(echo $1 | sed -e 's|^[^/]*//||' -e 's|[^/]*$||')
port=$(echo $1 | sed -e 's|^.*:||')

shift
cmd="$@"

until PGPASSWORD=$POSTGRES_PASSWORD psql -h "$host" -p "$port" -U "postgres" -c '\q'; do
  >&2 echo "Postgres is unavailable - sleeping"
  sleep 1
done

>&2 echo "Postgres is up - executing command"
exec $cmd