#!/bin/sh
# Production start for the backend, on any Linux host (run from the backend folder).
#
#   PORT                 port the host gives us (default 8000)
#   FORWARDED_ALLOW_IPS  address(es) of the host's proxy, so rate limits see the
#                        visitor's address, not the proxy's (D-033). Default: only
#                        127.0.0.1. Set it to the proxy's addresses or ranges.
#                        Never "*": uvicorn then takes the left-most forwarded
#                        address, which the visitor controls (D-038).
#
# Every other setting comes from environment variables (see .env.example and
# docs/deploy.md). The app itself refuses to start with unsafe production settings.
set -eu

uv run --no-dev python -m app.cli prestart

exec uv run --no-dev uvicorn app.main:app \
    --host 0.0.0.0 \
    --port "${PORT:-8000}" \
    --proxy-headers \
    --forwarded-allow-ips "${FORWARDED_ALLOW_IPS:-127.0.0.1}" \
    --no-access-log
