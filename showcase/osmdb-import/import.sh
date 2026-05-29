#!/bin/sh
# Initialize required extensions (idempotent) and (re)import the OSM .pbf.
# `osm2pgsql --create` drops & recreates the OSM tables, giving you the
# "delete + reimport" behavior on every run.
set -eu

: "${PGHOST:?must be set}"
: "${PGUSER:?must be set}"
: "${PGDATABASE:?must be set}"
: "${PBF_FILE:?must be set (e.g. /data/malta-260527.osm.pbf)}"

echo "[import] ensuring postgis + hstore extensions"
psql -v ON_ERROR_STOP=1 -c \
  "CREATE EXTENSION IF NOT EXISTS postgis; CREATE EXTENSION IF NOT EXISTS hstore;"

echo "[import] running osm2pgsql on ${PBF_FILE}"
exec osm2pgsql \
  --create \
  --slim \
  --hstore \
  --cache="${OSM2PGSQL_CACHE_MB:-2000}" \
  -H "${PGHOST}" \
  -U "${PGUSER}" \
  -d "${PGDATABASE}" \
  "${PBF_FILE}"
