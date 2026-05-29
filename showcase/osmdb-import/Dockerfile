FROM debian:bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      osm2pgsql postgresql-client ca-certificates \
 && rm -rf /var/lib/apt/lists/*

COPY import.sh /usr/local/bin/import.sh
RUN chmod +x /usr/local/bin/import.sh

WORKDIR /data
ENTRYPOINT ["/usr/local/bin/import.sh"]
