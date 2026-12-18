#!/usr/bin/env bash
# Creates infra/docker/.env from .env.example with generated secrets. Never overwrites.
set -euo pipefail
cd "$(dirname "$0")/../infra/docker"
[ -f .env ] && { echo ".env exists, left untouched"; exit 0; }
sed -e "s|^S3_SECRET_HRSH=.*|S3_SECRET_HRSH=$(openssl rand -hex 24)|" \
    -e "s|^S3_SECRET_DOCSTUDIO=.*|S3_SECRET_DOCSTUDIO=$(openssl rand -hex 24)|" \
    -e "s|^S3_STS_SIGNING_KEY=.*|S3_STS_SIGNING_KEY=$(openssl rand -base64 32)|" .env.example > .env
chmod 600 .env
echo "wrote infra/docker/.env"
