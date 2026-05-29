# Multi-stage build for osmpid-ui (SvelteKit + adapter-node).
#
# Stage 1 (build): install all deps, produce build/.
# Stage 2 (runtime): node:slim, prod deps only, runs the standalone server
#                    on PORT (default 3000) as a non-root user.
#
# The API target is NOT baked in — the running container reads
# OSMPID_API_BASE at runtime and proxies /api/* to the service, so one
# image works across every environment.
#
#   docker build -t osmpid-ui .
#   docker run -p 3000:3000 -e OSMPID_API_BASE=http://host:8000 osmpid-ui

FROM node:24-alpine AS build
WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

RUN npm run build && npm prune --omit=dev


FROM node:24-alpine AS runtime
WORKDIR /app
ENV NODE_ENV=production
ENV PORT=3000
ENV HOST=0.0.0.0
# Default for local `docker run`; override in compose/k8s to the internal
# service address (e.g. http://api:8000).
ENV OSMPID_API_BASE=http://localhost:8000

COPY --from=build /app/build ./build
COPY --from=build /app/node_modules ./node_modules
COPY --from=build /app/package.json ./package.json

EXPOSE 3000
USER node
CMD ["node", "build"]
