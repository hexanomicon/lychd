---
title: Vessel
description: How the LychD application service starts and when it counts as alive or ready. Covers the single start request, the setup and preparation steps that create roles and migrate the database, the supervisor that runs HTTP and the Ghoul, the health checks, the container image contract and the open questions for the first start.
icon: material/skull-scan
---

# :material-skull-scan: Vessel

> _Alive is not the same as ready._

!!! summary "Introduction"
    Vessel is the LychD application service, built with Litestar. It always runs in a rootless container next to a LychD-managed PostgreSQL container. One start request prepares the database, starts HTTP and brings up the [Ghoul](ghouls.md).

!!! note "Design draft"
    This page records the first-start design for issue #19, which is not built yet. [Open questions](#open-questions) lists what is still undecided.

## Starting

Operators and contributors start only Vessel. The start follows the same sequence for an immediate start and for an on-demand start.

1. [Reactor](../reactor.md#starting-vessel) waits until managed PostgreSQL accepts connections and requests one Vessel start.
2. A short-lived setup step runs from the Vessel image with the bootstrap credentials. It creates the table owner and runtime roles, fixes ownership on an existing database and enables extensions such as `pgvector` when a feature needs them. It retries the connection briefly, in case PostgreSQL is still settling.
3. A short-lived preparation step runs from the same image with the table owner credentials. It checks the schema revision and applies missing migrations once, then removes the runtime role's right to change `lychd_db_version`. It stops on a failure or an unexpected database state.
4. The long-running container runs with the runtime credentials only and supervises two processes: HTTP, then the Ghoul. The Ghoul claims no job until this release owns the HTTP listener and the database works.
5. Once the Ghoul is operational, Vessel reports ready.

Each step runs only if the one before it succeeded. The units that `bind` generates carry this order with `Requires=` and `After=`: setup after PostgreSQL, preparation after setup and Vessel after preparation. Reactor does not order the steps itself. The command names `lychd db setup` and `lychd db prepare` are proposals.

The first migration creates the queue tables, and the schema revision lives in the `lychd_db_version` table. A missing table on an empty database means first initialization. An empty or unknown state on a later start is an error, because a matching revision alone does not prove the tables exist. Two simultaneous starts run at most one migration. [Workers covenant](../../covenants/14-workers.md#starting-the-ghoul)

The supervisor reuses the Litestar commands (`litestar run` for HTTP and `litestar queues run` for the Ghoul) and keeps the queue's `external` placement. Starting more HTTP processes never adds job consumers. [CLI covenant](../../covenants/19-cli.md#decision)

## Alive and ready

Two checks run on the same port and answer two questions. The operator sees one status with a reason.

| Situation | `GET /health` | `GET /health/ready` | Action |
| --- | --- | --- | --- |
| HTTP up, database reachable, schema matches, Ghoul operational | 200 | 200 | Accept work. A busy Ghoul still counts as operational. |
| PostgreSQL stops responding while running | 200 | 503 | Pause new work, keep diagnostics and recheck when the database returns. |
| The Ghoul crashes | 200 | 503 | Restart the Ghoul with bounded retries. Skip migration. |
| HTTP fails to start | no answer | no answer | Exit non-zero and report the cause through the service manager. |

Readiness checks database access, the schema revision, the required tables and the Ghoul within a timeout. It reads state only: it never enqueues a job and never restarts anything. A 503 alone must not trigger a restart, so an outage does not make a supervisor stop Vessel. [Backend covenant](../../covenants/11-backend.md#decision)

## Database roles

Three roles keep each step to the rights it needs. The bootstrap role exists only for initialization and for the setup step. The table owner changes tables during preparation. The runtime role reads and adds rows but cannot create, alter or drop tables. Because the runtime role could otherwise edit `lychd_db_version`, preparation revokes its `INSERT`, `UPDATE` and `DELETE` there after every migration, and a test checks that the change is refused.

On an existing database the setup step changes ownership object by object, because `REASSIGN OWNED` is refused for the bootstrap role. It covers tables, views and sequences in the `public` schema. Functions and custom types are not covered yet. Each role reads its password from a mounted secret file, and the roles do not stop a compromised Vessel from reading what it may read.

## Container image

Vessel runs from a locally built image, and the same image runs the preparation step. [Services covenant](../../covenants/08-services.md#vessel-image)

## Open questions

- How does the sandbox fit? Vessel is containers only. The plan is nono with Landlock plus a separate proxy container, and no internet for Vessel or any other container unless the config allows it. The rest is not decided, so this page leaves it out.
- Which credential files does Vessel read, who creates them, and where does each role find its own? Credentials come from files, never from the command line.
- If PostgreSQL turns out to be corrupted, Reactor needs to roll it back so that Vessel can start and make changes. How does that work, and who triggers it? This belongs to [Reactor](../reactor.md).
- Should the setup step cover functions and custom types when it takes over an existing database?
- If no `lychd.toml` is found in the mounted Codex directory, does Vessel refuse to start? The proposal is to refuse, since there is no longer a defaults-only start.
- How long may a Core replacement wait for active jobs, and what happens at the deadline? The upgrade is deferred, the blocking job is reported and the old release keeps serving.
- What are the final command names for the setup and preparation steps? Once they exist, `bind` adds a unit for each.
