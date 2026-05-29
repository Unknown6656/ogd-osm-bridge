# Minimal dev runner. Cross-platform — needs `make`, `uv`, `npm` on PATH.
#
#   make dev      Run service (GeoParquet backend) + UI in parallel. Ctrl-C stops both.
#   make service  Run only the FastAPI service on :4010.
#   make ui       Run only the SvelteKit UI on :5173.
#   make test     Run the osmpid-core test suite.
#
# Override the dataset path with: make dev DATA=path/to/parquet

DATA ?= data/switzerland-parquet/parquet

export OSMPID_OSM_BACKEND := geoparquet
# Anchor to repo root so the path survives the `cd osmpid-service` recipe step.
export OSMPID_GEOPARQUET_PATH := $(abspath $(DATA))

.PHONY: dev service ui test

dev:
	$(MAKE) -j2 service ui

service:
	cd osmpid-service && uv run osmpid-service

osmpid-ui/node_modules:
	cd osmpid-ui && npm install

ui: osmpid-ui/node_modules
	cd osmpid-ui && npm run dev

test:
	cd osmpid-core && uv run pytest

dev-docker:
	docker compose -f docker-compose_dev.yaml up --build --watch