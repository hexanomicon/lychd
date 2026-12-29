---
title: Setups
description: Linux walkthrough for running Vessel and PostgreSQL with bind, and for running Vessel from a checkout until its image exists.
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

1. The operator stores four different values in Podman secrets. Bind does not create secrets, and no value belongs in the Codex.
    - `lychd_db_password` — the database administrator's password
    - `lychd_db_owner_password` — the password for the migration job
    - `lychd_db_runtime_password` — the password for Vessel
    - `lychd_app_secret_key` — the application key
2. PostgreSQL keeps its data in `~/.local/share/lychd/postgres/data/`, which `lychd install` creates. Until then, create it with `mkdir -p` and `chmod 700`. Vessel and the migration job also need the folder `~/.config/lychd/`, even without a `lychd.toml` in it.
3. `lychd bind` registers `lychd-provision.service`, `lychd-postgres.service`, `lychd-migrate.service`, `lychd-vessel.service` and `lychd-network.service`, and starts none of them.
4. `systemctl --user start lychd-provision.service` creates the database and its roles. This is needed once.
5. `systemctl --user start lychd-postgres.service` returns once PostgreSQL accepts connections.
6. After the [first migration](startup.md#starting-the-services), `systemctl --user start lychd-vessel.service` starts Vessel. It responds at `http://127.0.0.1:7134/health`.

## Vessel from a checkout

!!! note "Until the image exists"
    The [Vessel image](https://github.com/hexanomicon/lychd/issues/19) is not built yet, so step 6 above cannot work. Contributors can run Vessel directly against the PostgreSQL that bind registered.

The contributor follows steps 1 to 5 and leaves `lychd-vessel.service` stopped. `SERVER__DATABASE__USER` is `lychd_owner`, and the value of `lychd_db_owner_password` goes into `SERVER__DATABASE__PASSWORD`, which also enables PostgreSQL. Vessel then connects as the table owner to `localhost` at the `port` in `lychd.toml`.

```sh
litestar --app lychd.app:create_app database upgrade --no-prompt
litestar --app lychd.app:create_app run --host 127.0.0.1 --port 7134
```
