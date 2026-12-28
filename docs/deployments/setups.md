---
title: Setups
description: Linux walkthrough for running Vessel and PostgreSQL with bind, and for building the Vessel image from a checkout.
icon: material/transit-connection-variant
---

# :material-transit-connection-variant: Setups

> _Set each vessel on the shore it knows._

!!! summary "Introduction"
    LychD has one supported setup: Vessel and PostgreSQL in rootless Podman containers, registered by `lychd bind`. This walkthrough covers Linux with systemd. See [Startup](startup.md) for what bind does and when the services start.

## Vessel and PostgreSQL in containers

The operator saves the settings in `lychd.toml`, normally `~/.config/lychd/lychd.toml`. Every value below is optional. A different database `port` helps when another PostgreSQL already uses 5432.

```toml
[server]
port = 7134

[server.database]
port = 15432
```

A `port` other than the default needs an [approval](../sepulcher/extensions/runes.md#approvals). For this example, `~/.local/share/lychd/reactor/policy.toml` contains:

```toml
ports = [15432]
```

1. A contributor [builds the Vessel image](#building-the-vessel-image) first. The operator stores four different values in Podman secrets. Bind does not create secrets, and no value belongs in the Codex.
    - `lychd_db_password` — the database administrator's password
    - `lychd_db_owner_password` — the password for the migration job
    - `lychd_db_runtime_password` — the password for Vessel
    - `lychd_app_secret_key` — the application key
2. PostgreSQL keeps its data in `~/.local/share/lychd/postgres/data/`, which `lychd install` creates. Until then, create it with `mkdir -p` and `chmod 700`.
3. `lychd bind` registers `lychd-provision.service`, `lychd-postgres.service`, `lychd-migrate.service`, `lychd-vessel.service` and `lychd-network.service`, and starts none of them.
4. `systemctl --user start lychd-provision.service` creates the database and its roles. This is needed once.
5. `systemctl --user start lychd-postgres.service` returns once PostgreSQL accepts connections.
6. After the [first migration](startup.md#starting-the-services), `systemctl --user start lychd-vessel.service` starts Vessel and returns once it responds at `http://127.0.0.1:7134/health`.

## Building the Vessel image

Bind runs `localhost/lychd:latest`, which Podman never downloads. A contributor builds it from a checkout with `make image`, and then runs `lychd bind` again so that the generated files pin the new build.

```sh
make image
lychd bind
```

The image holds no credential and no `lychd.toml`. The migration job runs `lychd db prepare` as `lychd_owner`, and Vessel runs `python -m lychd.runtime` as `lychd_runtime`. Each reads its password from the file that bind mounts under `/run/secrets`.

A Vessel with PostgreSQL therefore always runs in this image. A database password is never a setting, so `SERVER__DATABASE__PASSWORD` and `SERVER__DATABASE__URL` are refused. A contributor who needs Vessel on the host without a database sets `SERVER__DATABASE__PROFILE=memory`.

```sh
SERVER__DATABASE__PROFILE=memory litestar --app lychd.app:create_app run --host 127.0.0.1 --port 7134
```
