# Minimal dev runner. Cross-platform — needs `make`, `uv`, `npm` on PATH.
#
#   make dev                 Run the full stack via docker compose.
#   make dev-osmapi          Local service (osm_api backend) + UI in parallel. Ctrl-C stops both.
#   make dev-geoparquet      Local service (geoparquet backend) + UI in parallel.
#   make service             Run only the FastAPI service on :4010 (default backend).
#   make service-osmapi      Run only the FastAPI service on :4010 with osm_api backend.
#   make service-geoparquet  Run only the FastAPI service on :4010 with geoparquet backend.
#   make ui                  Run only the SvelteKit UI on :5173.
#   make test                Run the osmpid-core test suite.
#
# Override the dataset path with: make dev-geoparquet DATA=path/to/parquet

DATA ?= data/switzerland-parquet/parquet

# Anchor to repo root so the path survives the `cd osmpid-service` recipe step.
export OSMPID_GEOPARQUET_PATH := $(abspath $(DATA))

.PHONY: dev dev-local dev-osmapi dev-geoparquet service service-osmapi service-geoparquet ui test

dev-osmapi: export OSMPID_OSM_BACKEND := osm_api
dev-osmapi: dev-local

dev-geoparquet: export OSMPID_OSM_BACKEND := geoparquet
dev-geoparquet: dev-local

dev-local:
	$(MAKE) -j2 service ui

service-osmapi: export OSMPID_OSM_BACKEND := osm_api
service-osmapi: service

service-geoparquet: export OSMPID_OSM_BACKEND := geoparquet
service-geoparquet: service

service:
	cd osmpid-service && uv run fastapi run src/osmpid_service/app.py --host 0.0.0.0 --port 4010

ui: 
	cd osmpid-ui && npm run dev

test:
	cd osmpid-core && uv run pytest

dev:
	docker compose -f docker-compose_dev.yaml up --build --watch
