---
title: Vessel
description: How the LychD application service starts and when it counts as alive or ready. Covers the single start request, how a fresh cluster, an ordinary start and an upgrade differ, the supervisor that runs HTTP and the Ghoul, the health checks, the container image contract and the open questions for the first start.
icon: material/skull-scan
---

# :material-skull-scan: Vessel

> _Alive is not the same as ready._

!!! summary "Introduction"
    Vessel is the LychD application service, built with Litestar. It always runs in a rootless container next to a LychD-managed PostgreSQL container. One start request prepares the database, starts HTTP and brings up the [Ghoul](ghouls.md).

!!! note "Design draft"
    This page records the first-start design for issue #19, which is not built yet. [Open questions](#open-questions) lists what is still undecided.

## Starting

Operators and contributors start only Vessel. The sequence depends on the state of the database.

| Case | What runs |
| --- | --- |
| Fresh cluster | A one-time provisioning job creates the database, the three roles and the `pgvector` extension, using the bootstrap credentials. A one-shot migration from the Vessel image then applies the initial migrations as the table owner. Vessel starts last. |
| Ordinary start | [Reactor](../reactor.md#starting-vessel) waits until managed PostgreSQL accepts connections and requests one Vessel start. Vessel runs once with the runtime credentials. No provisioning and no migration run. |
| Upgrade or restore | Only the approved one-shot migration job receives the owner credentials. A schema mismatch at a normal start never starts it. |

On an ordinary start, Vessel checks the schema revision and the required tables with the runtime credentials before it serves HTTP. It stops on a schema it does not recognize. Then the long-running container supervises two processes: HTTP, then the Ghoul. The Ghoul claims no job until this release owns the HTTP listener and the database works. Once it is operational, Vessel reports ready.

`systemctl --user start lychd-vessel.service` returns once `GET /health` answers, so it does not wait for the Ghoul. A Vessel that exits again and again, for example on a database that was never migrated, is restarted. systemd gives up after five starts within five minutes, and the operator runs `systemctl --user reset-failed lychd-vessel.service` after fixing the cause. [Startup](../../deployments/startup.md#starting-the-services) has the whole first-start flow.

The units that `bind` generates carry the order with `Requires=` and `After=`. Starting Vessel starts PostgreSQL first. The provisioning and migration jobs are separate units that run only when requested. The migration command is `lychd db prepare`.

A retained database keeps its data and its matching credentials. Vessel stops on missing roles, a credential mismatch or an unknown revision. It never resets passwords or changes ownership by itself. A required migration runs only during an approved upgrade or restore.

The first migration creates the queue tables, and the schema revision lives in the `lychd_db_version` table. A missing table on an empty database means first initialization. An empty or unknown state on a later start is an error, because a matching revision alone does not prove the tables exist. Two simultaneous starts run at most one migration. [Workers covenant](../../covenants/14-workers.md#starting-the-ghoul)

The supervisor reuses the Litestar commands (`litestar run` for HTTP and `litestar queues run` for the Ghoul) and keeps the queue's `external` placement. Starting more HTTP processes never adds job consumers. [CLI covenant](../../covenants/19-cli.md#decision)

## Alive and ready

Two checks run on the same port and answer two questions. The operator sees one status with a reason.

| Situation | `GET /health` | `GET /health/ready` | Action |
| --- | --- | --- | --- |
| HTTP up, database reachable, schema matches, Ghoul operational | 200 | 200 | Accept work. A busy Ghoul still counts as operational. |
| PostgreSQL stops responding while running | 200 | 503 | Pause new work, keep diagnostics and recheck when the database returns. |
| The Ghoul crashes | 200 | 503 | Restart the Ghoul after a growing pause, and skip migration. |
| HTTP fails to start | no answer | no answer | Exit non-zero and report the cause through the service manager. |

Readiness checks database access, the schema revision, the required tables and the Ghoul within a timeout. It reads state only: it never enqueues a job and never restarts anything. A 503 alone must not trigger a restart, so an outage does not make a supervisor stop Vessel. For the same reason the unit that `bind` generates waits on `/health` and not on `/health/ready`: a Vessel that still serves must not be stopped because the Ghoul is down. [Backend covenant](../../covenants/11-backend.md#decision)

A Ghoul that ends more than five times within five minutes is not restarted again. HTTP keeps serving, readiness stays at 503 and the operator restarts Vessel after fixing the cause.

## Stopping

The generated unit gives Vessel 50 seconds to stop. The supervisor first lets the Ghoul finish its jobs for up to 30 seconds and then gives HTTP 10 seconds, so Podman's default of 10 seconds would kill both too early. The unit stays below the 90 seconds after which systemd would give up on its own.

## Database roles

Three roles keep each part to the rights it needs. The bootstrap role exists only for provisioning and for explicit admin repair. The table owner changes tables and is held only by the migration job. The runtime role serves HTTP and the Ghoul. It cannot create, alter or drop tables.

Migrations grant the runtime role access to each application table, one object at a time. A broad grant followed by a later revoke is not used. The runtime role keeps read-only access to `lychd_db_version`, even when a migration fails. Each role reads its password from its own mounted secret file, and no setting, environment variable or TOML key can override that. The roles limit what a compromised Vessel can change. They do not stop it from reading what it may read.

## Container image

Vessel runs from a locally built image, and the same image runs the migration job. [Services covenant](../../covenants/08-services.md#vessel-image)

## Open questions

- How does the sandbox fit? Vessel is containers only. The plan is nono with Landlock plus a separate proxy container, and no internet for Vessel or any other container unless the config allows it. The rest is not decided, so this page leaves it out.
- Vessel and the migration job receive their role name and secret file name through `SERVER__DATABASE__USER` and `SERVER__DATABASE__PASSWORD_SECRET`. Credentials must not be overridable from the environment. `lychd bind` already sets both in the units it generates, and Vessel reads them, so the maintainers' answer is still needed. Do these two names count?
- The provisioning job creates `pgvector`, because only the administrator can create an extension and the table owner cannot. Does a later extension also belong to that job, and who adds it?
- If PostgreSQL turns out to be corrupted, Reactor needs to roll it back so that Vessel can start and make changes. How does that work, and who triggers it? This belongs to [Reactor](../reactor.md).
- If no `lychd.toml` is found in the mounted Codex directory, does Vessel refuse to start? The proposal is to refuse, since there is no longer a defaults-only start. The code in #45 still starts with defaults when the file is absent.
- How long may a Core replacement wait for active jobs, and what happens at the deadline? The upgrade is deferred, the blocking job is reported and the old release keeps serving.
