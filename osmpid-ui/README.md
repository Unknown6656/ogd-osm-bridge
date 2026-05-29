# osmpid-ui

SvelteKit frontend for the **OSM Persistent ID** (OSMPID) service. Implements
the AIADL "Cobalt" design across three routes:

| Route       | Purpose                                                            |
| ----------- | ----------------------------------------------------------------- |
| `/`         | Concept home — Cobalt hero, live validate demo, full explanation. |
| `/validate` | Validate an OSMPID against current OSM state.                      |
| `/generate` | Generate a fresh OSMPID for an OSM element.                        |

All validation/generation logic lives in **`../osmpid-service`** — this app only
renders the UI and calls those endpoints. The only client-side logic is the
parsing/formatting needed to colour the ID "anatomy" motif (`src/lib/osmpid.ts`).

## Architecture

```
browser ──fetch /api/validate──▶ SvelteKit node server ──▶ osmpid-service /validate
                                  (src/routes/api/[...path])   ($OSMPID_API_BASE)
```

The browser always calls the **same-origin** `/api/*` proxy; the Node server
forwards to the service at `OSMPID_API_BASE`. This means:

- **`OSMPID_API_BASE` is a runtime setting** — set it when the container starts,
  no rebuild to retarget. One built image works for every environment.
- No CORS dependency, and the service URL can stay internal (e.g. `http://api:8000`).

## Develop

```sh
npm install
npm run dev          # http://localhost:5173
```

By default the proxy targets `http://localhost:8000`. Override via `.env`
(copy `.env.example`) or inline:

```sh
OSMPID_API_BASE=http://localhost:8000 npm run dev
```

Run the service alongside it (from `../osmpid-service`):

```sh
uv run fastapi run src/osmpid_service/app.py --port 8000
```

## Build & run (production)

```sh
npm run build
OSMPID_API_BASE=http://localhost:8000 PORT=3000 node build
```

## Docker

```sh
docker build -t osmpid-ui .
docker run -p 3000:3000 -e OSMPID_API_BASE=http://host.docker.internal:8000 osmpid-ui
```

The image is multi-stage (build → `node:24-alpine` runtime), runs as a non-root
user, listens on `PORT` (default 3000), and reads `OSMPID_API_BASE` at runtime.

## docker-compose

The root `docker-compose.yaml` wires `ui` to the `api` service over the internal
network:

```yaml
ui:
  build: { context: ./osmpid-ui }
  ports: ['3000:3000']
  environment:
    OSMPID_API_BASE: http://api:8000
  depends_on: [api]
```

```sh
docker compose up --build      # UI on :3000, API on :8000
```

## Configuration

| Variable          | Default                 | Description                                    |
| ----------------- | ----------------------- | ---------------------------------------------- |
| `OSMPID_API_BASE` | `http://localhost:8000` | Service base URL the `/api` proxy forwards to. |
| `PORT`            | `3000`                  | Bind port (adapter-node).                      |
| `HOST`            | `0.0.0.0`               | Bind address (adapter-node).                   |
