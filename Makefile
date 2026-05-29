COMPOSE_DEV = docker compose -f dockerfile-compose-dev.yml

.PHONY: build up

build:
	$(COMPOSE_DEV) build

up:
	$(COMPOSE_DEV) up
