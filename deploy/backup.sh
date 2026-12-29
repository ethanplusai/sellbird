#!/bin/sh
# Back up Sellbird to ./backups and keep the newest 14. Safe while it runs.
# The files hold customer data and keys: copy them off this server only
# encrypted.
set -eu
umask 077
cd "$(dirname "$0")"
mkdir -p backups
chmod 700 backups
out="backups/sellbird-$(date +%Y%m%d-%H%M%S).tar.gz"
trap 'rm -f "$out.part"' EXIT
: > "$out.part"
chmod 600 "$out.part"
docker exec sellbird python /app/entrypoint.py backup >> "$out.part"
gzip -t "$out.part"
tar -tzf "$out.part" | grep -qx 'data/sellbird.db'
mv "$out.part" "$out"
ls -1t backups/sellbird-*.tar.gz | tail -n +15 | while read -r old; do rm -f -- "$old"; done
echo "Saved $out"
