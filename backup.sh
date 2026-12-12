#!/bin/sh
# Invoke from a scheduler on the Docker host. The ZIP contains private data.
set -eu
umask 077
cd "$(dirname "$0")"
directory=${1:-./backups}
mkdir -p "$directory"
temp=$(mktemp "$directory/.bouffe-XXXXXXXX")
trap 'rm -f "$temp"' EXIT
trap 'exit 1' HUP INT TERM
docker compose exec -T bouffe python manage.py backup > "$temp"
test -s "$temp"
docker compose exec -T bouffe python manage.py verify < "$temp"
final="$directory/bouffe-$(date -u +%Y%m%dT%H%M%SZ)-${temp##*-}.zip"
mv "$temp" "$final"
trap - EXIT
printf 'Verified backup saved to %s\n' "$final"
