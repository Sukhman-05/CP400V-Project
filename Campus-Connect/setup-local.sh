#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
mkdir -p .secrets
for name in db-admin-password app-password; do
  if [ ! -s ".secrets/$name" ]; then
    openssl rand -hex 24 > ".secrets/$name"
  fi
  # Compose mounts these read-only for services using different container UIDs.
  # The private host directory prevents traversal by other local users.
  chmod 644 ".secrets/$name"
done
chmod 700 .secrets
