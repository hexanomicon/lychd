---
title: Setups
description: Two Linux bind walkthroughs for native Vessel with managed PostgreSQL and containerized Vessel with operator-managed PostgreSQL.
icon: material/transit-connection-variant
---

# :material-transit-connection-variant: Setups

> _Set each vessel on the shore it knows._

!!! summary "Introduction"
    These examples use rootless Podman and systemd on Linux. The operator puts the selected settings in `lychd.toml`, normally `~/.config/lychd/lychd.toml`. See [Startup](startup.md) for what bind does and when the services actually start.

| Setup | Vessel runs in | PostgreSQL runs in | Address from Vessel |
| --- | --- | --- | --- |
| A | Native Linux process | LychD-managed container | `127.0.0.1:15432` |
| B | LychD-managed container | Existing operator-managed service | A hostname reachable from the container |

## A. Native Vessel, managed PostgreSQL

!!! note "Contributor workflow"
    This setup suits development on Vessel itself. The first managed install runs Vessel in a container, and bind does not register a native Vessel.

```toml
[server]
container = false
host = "127.0.0.1"
port = 8000

[server.database]
managed = true
host = "127.0.0.1"
port = 15432
user = "lich"
database = "lychd"
```

1. The operator supplies the database password through the user Podman secret `lychd_db_password` (or the name in `password_secret`).
2. Run `lychd bind`. It registers `lychd-postgres.service` and `lychd-network.service`, but no Vessel service. PostgreSQL keeps its data in `~/.local/share/lychd/postgres/data/`, which `lychd install` creates; until then, create it with `mkdir -p` and `chmod 700`.
3. Start `lychd-postgres.service` as described in [Startup](startup.md#starting-the-services). Wait until PostgreSQL accepts connections.
4. The native launcher supplies the same database password as `SERVER__DATABASE__PASSWORD` via its environment, and the application signing key as `SERVER__WEB__SECRET_KEY`. Apply the database migrations as described in [Startup](startup.md#starting-the-services), then start Vessel with `litestar --app lychd.app:create_app run --host 127.0.0.1 --port 8000`. Confirm it responds at `http://127.0.0.1:8000/health`.

## B. Containerized Vessel, existing PostgreSQL

```toml
[server]
container = true
port = 8000

[server.web]
image = "ghcr.io/hexanomicon/lychd:latest"

[server.database]
managed = false
profile = "postgres"
host = "db.example.internal"
port = 5432
user = "lich"
database = "lychd"
```

1. The operator replaces the example hostname with a reachable PostgreSQL endpoint and pins an approved Vessel image by digest. PostgreSQL must already allow connections from Vessel’s network; loopback in the container points back to Vessel.
2. Supply the app key in Podman secret `lychd_app_secret_key` and the existing database role password in `lychd_db_password`. The generated Vessel unit passes the password into the container; it stays out of the Codex.
3. Run `lychd bind`. It registers `lychd-vessel.service` and `lychd-network.service`, with no managed PostgreSQL service.
4. After checking PostgreSQL from Vessel’s network, start `lychd-vessel.service`. Confirm Vessel serves requests with `curl --fail http://127.0.0.1:8000/health`.

!!! note "Scope"
    The examples assume no additional Runes. Secrets belong to the operator, and bind does not provision them. Bind replaces every service it registered earlier, so switching between the examples removes the services of the other one. Running services must stop first.
