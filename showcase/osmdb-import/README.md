# osmdb-import

PostGIS-in-Docker plus a one-shot `osm2pgsql` import service.

## Layout

- `docker-compose.yml` — `db` (PostGIS) + `import` (profile-gated runner)
- `Dockerfile` — minimal Debian image with `osm2pgsql` + `psql`
- `import.sh` — runs on each import: ensures `postgis` + `hstore` extensions (idempotent), then `osm2pgsql --create`
- `data/` — bind-mounted into the import container at `/data`; put your `.pbf` here
- `.env.example` — copy to `.env` and tweak

## Quick start

```sh
cp .env.example .env
# put your pbf in ./data/ and point PBF_FILE at it in .env

# 1) start the database
docker compose up -d db

# 2) (re)import — drops & recreates OSM tables via `osm2pgsql --create`
docker compose --profile import up --build import
```

## Configure the PBF source

Edit `.env`:

- `PBF_FILE=/data/<your-file>.osm.pbf` — path *inside* the container. `./data/`
  on the host is mounted at `/data`, so drop the file there.
- To use a remote source, just `curl` it into `./data/` first, e.g.
  `curl -L -o data/malta.osm.pbf https://download.geofabrik.de/europe/malta-latest.osm.pbf`.

## Reset / delete the data

- **Reimport** (re-creates OSM tables, keeps everything else):
  `docker compose --profile import up import`
- **Full wipe** of the database volume:
  `docker compose down -v`

## Connecting from the host

The DB is published on `${POSTGRES_PORT}` (default 5432):

```sh
psql -h localhost -U osm -d osm -c "SELECT count(*) FROM planet_osm_point;"
```
