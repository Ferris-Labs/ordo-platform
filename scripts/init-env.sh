#!/usr/bin/env bash
# Creates infra/docker/.env from .env.example with generated secrets. An existing .env keeps its values
# and only gets the entries it lacks (new in a later version), each with a generated secret.
set -euo pipefail
cd "$(dirname "$0")/../infra/docker"
touch .env && chmod 600 .env
while IFS= read -r line; do
  name=${line%%=*}
  case "$line" in ''|'#'*) continue ;; esac
  grep -q "^$name=" .env && continue
  case "$line" in
    S3_STS_SIGNING_KEY=change-me) echo "$name=$(openssl rand -base64 32)" ;;
    *=change-me) echo "$name=$(openssl rand -hex 24)" ;;
    *) echo "$line" ;;
  esac >> .env
done < .env.example
sed -i.bak "s|^ORDO_VERSION=.*|$(grep '^ORDO_VERSION=' .env.example)|" .env && rm .env.bak
echo "infra/docker/.env is complete"
