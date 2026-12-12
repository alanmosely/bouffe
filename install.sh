#!/bin/sh
# Run in a fresh, private project directory on the target server.
set -eu
cd "$(dirname "$0")"
umask 077
case "$#:${1-}" in
  0:) action=install ;;
  1:--empty) action=empty ;;
  1:--check) action=verify ;;
  *) echo 'Usage: sh install.sh [--check | --empty]' >&2; exit 2 ;;
esac
if [ "$action" = empty ]; then
  if [ -e bouffe-backup.zip ]; then
    echo 'A transfer archive is present. Use sh install.sh to restore it.' >&2
    exit 1
  fi
elif [ ! -s bouffe-backup.zip ]; then
  echo 'Missing bouffe-backup.zip. Supply a full backup or use --empty for a new cookbook.' >&2
  exit 1
fi
command -v docker >/dev/null
docker compose version >/dev/null
docker info >/dev/null
if [ ! -e .env ]; then
  if [ "$action" = verify ]; then
    export BOUFFE_PASSWORD=verification-only
  else
    secret=$(openssl rand -hex 24)
    test -n "$secret"
    (set -C; printf 'BOUFFE_PASSWORD=%s\n' "$secret" > .env)
    echo 'Created .env with a unique household password. Save it privately.'
  fi
fi
docker compose config --quiet
existing=$(docker compose ps --all --quiet bouffe)
if [ -n "$existing" ]; then
  echo 'An installation already exists. See README.md for upgrades.' >&2
  exit 1
fi
docker compose build bouffe
if [ "$action" = empty ]; then
  docker compose run --rm --no-deps -T bouffe python manage.py empty
else
  docker compose run --rm --no-deps -T bouffe python manage.py "$action" < bouffe-backup.zip
  if [ "$action" = verify ]; then
    echo 'Trial restore passed. Run sh install.sh to install.'
    exit 0
  fi
fi
if ! docker compose up -d --wait --wait-timeout 90 bouffe; then
  echo 'Data was initialised. Check docker compose logs bouffe, then retry docker compose up -d --wait without restoring again.' >&2
  exit 1
fi
docker compose exec -T bouffe python manage.py check
docker compose port bouffe 8077
echo 'Bouffe is ready. Follow the private HTTPS setup in README.md.'
