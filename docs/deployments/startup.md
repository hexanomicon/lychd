---
title: Startup
description: Where the first approved Codex comes from, what bind registers, and how operators start the LychD services on demand or at login.
icon: material/play-box-outline
---

# :material-play-box-outline: Startup

> _An approved inscription precedes the summons._

!!! summary "Introduction"
    `lychd bind` validates the Codex and registers Podman Quadlets with the systemd user manager. It does not start services. The [setup](setups.md) lists each step.

## The first approved configuration

For the current manual flow, the operator prepares and reviews `lychd.toml` and any Runes before saving them to the Codex. On Linux, the active file is normally `~/.config/lychd/lychd.toml`. Credentials belong in Podman’s secret store, not in that file. Bind mounts each one as a file in the container that needs it. The [configuration covenant](../covenants/12-configuration.md) describes the protected approval and activation flow; `bind` does not implement that approval.

`lychd bind` checks the files together and registers launch definitions only for managed containers. An invalid file leaves the registered services intact. The current Vessel container definition mounts the Codex read-only. See [Runes](../sepulcher/extensions/runes.md#binding) for generated files and naming.

| Component | What bind registers |
| --- | --- |
| Vessel | `lychd-vessel.container` |
| Database creation | `lychd-provision.container`, which runs only when the operator starts it |
| Migration job | `lychd-migrate.container`, which runs only when the operator starts it |
| PostgreSQL | `lychd-postgres.container`, storing data in the Crypt's `postgres/data/` |
| Soulstone | A separate Quadlet for each Rune |

## Starting the services

The operator reviews the plan with `lychd bind --dry-run`, then runs `lychd bind`. The generated files do not contain an `[Install]` section and do not enable automatic startup.

Prepare the credentials, then create the database once with `systemctl --user start lychd-provision.service`. Start PostgreSQL with `systemctl --user start lychd-postgres.service`. The command returns once PostgreSQL accepts connections. On a new database, `systemctl --user start lychd-migrate.service` runs the first migration as the table owner and returns when it ends. This needs the Vessel image from [issue #19](https://github.com/hexanomicon/lychd/issues/19). Until then, contributors [migrate from a checkout](setups.md#vessel-from-a-checkout). The operator then starts Vessel with `systemctl --user start lychd-vessel.service`. Later starts need only this command. They create no database and run no migration. A working Vessel responds at `/health`. Start any model runtimes required by the selected workload before sending model requests.

A service that fails is restarted, but systemd gives up after five starts within five minutes. `journalctl --user -u lychd-vessel.service` shows why Vessel failed. After fixing the cause, the operator runs `systemctl --user reset-failed lychd-vessel.service` and starts it again. Without the reset, systemd can refuse the start until the five minutes have passed.

## On demand or immediately

Services start on demand by default. After a login or a reboot, nothing runs until the operator starts Vessel, which starts PostgreSQL first. `systemctl --user stop lychd-postgres.service` stops both, because Vessel needs the database.

[Reactor](../sepulcher/reactor.md#starting-vessel) will offer immediate startup as a setting. Until then, the operator can add a systemd target that starts Vessel at login. It belongs in `~/.config/systemd/user/lychd-autostart.target`, outside the folder that bind replaces.

```ini
[Unit]
Description=Start LychD at login
Wants=lychd-vessel.service

[Install]
WantedBy=default.target
```

| Step | Command |
| --- | --- |
| Load the new file | `systemctl --user daemon-reload` |
| Turn immediate startup on | `systemctl --user enable lychd-autostart.target` |
| Start at boot, before anyone logs in | `loginctl enable-linger` |
| Return to on-demand startup | `systemctl --user disable lychd-autostart.target` |

The target never creates the database or runs a migration, so both must be finished first. A Soulstone starts with Vessel when the target also lists it, such as `Wants=lychd-soulstone-qwen.service`.

Automated initialization and Reactor-managed startup are described in the [service integration design](../covenants/08-services.md#integration), not delivered by `bind`.
