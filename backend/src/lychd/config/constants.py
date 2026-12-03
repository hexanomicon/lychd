"""Fixed values: the loopback address, the database names and the pinned database image."""

HOST = "127.0.0.1"  # every LychD server listens here only: never reachable from other machines

# --- Database -------------------------------------------------------------------------

DB_USER = "lychd"
DB_NAME = "lychd"

# Official pgvector image (Postgres 18 + pgvector 0.8.7), pinned by digest. Fully qualified
# so Podman doesn't have to guess the registry.
PG_IMAGE = (
    "docker.io/pgvector/pgvector:0.8.7-pg18-trixie"
    "@sha256:ab49524d18df7200b74ac9a475e1db6297fc1eb57da4c214c63d10ecc4b754fa"
)
