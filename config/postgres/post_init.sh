#!/bin/bash
set -e
export PGPASSWORD="${PATRONI_SUPERUSER_PASSWORD}"
psql "$1" -v ON_ERROR_STOP=1 \
  -v min_ls="${SHARD_MIN_LS}" \
  -v max_ls="${SHARD_MAX_LS}" \
  -f /etc/patroni/init-shard.sql
