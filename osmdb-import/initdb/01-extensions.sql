-- Runs once on first DB init (when the pgdata volume is empty).
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS hstore;
