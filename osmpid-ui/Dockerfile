# Build
FROM node:24-bookworm-slim AS builder
WORKDIR /app
COPY package*.json pnpm-workspace.yaml ./
RUN corepack enable pnpm
RUN pnpm install

ENV CI=true

COPY . .
RUN pnpm run build
RUN pnpm prune --production
 
# Serve
FROM node:24-bookworm-slim
WORKDIR /app
 
RUN apt-get update && apt-get install -y --no-install-recommends && rm -rf /var/lib/apt/lists/*
 
COPY --from=builder /app/build build/
COPY --from=builder /app/node_modules node_modules/
COPY package.json .
EXPOSE 3000
ENV NODE_ENV=production
# CMD sleep 3000
CMD [ "node", "build" ]