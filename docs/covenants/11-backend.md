---
title: Backend
description: When Vessel loads PostgreSQL, how Altar checks the HTTP contract, and where sandbox rules and host launchers belong in the backend.
icon: material/star-shooting-outline
---

# :material-star-shooting-outline: Backend

> _The route defines the contract._

!!! summary "Introduction"
    Altar calls Vessel on installations with and without PostgreSQL. Vessel checks approved rules and delegates process and container operations to the runtime that owns the workload.

## Requirements

1. **Managed database** — Vessel requires the LychD-managed PostgreSQL and must never fall back to another storage mode.
2. **Client compatibility** — changes to API requests and responses must be checked against Altar before merge.
3. **Runtime ownership** — the domain checks workload permissions and limits. Runtime adapters apply the approved profile, own the processes they launch, and report which controls took effect.
4. **Health** — liveness must not depend on the database, and a separate check must report whether the database answers and its schema is current.

## Decision

Vessel's Litestar factory always registers the database and the [worker queue](14-workers.md#decision). A missing or invalid database setting stops startup with a message that names the setting, and no memory profile or external database replaces it (R1).

Litestar generates OpenAPI from the registered routes. CI regenerates Altar's TypeScript declarations and type-checks the client against them (R2).

### Health

`GET /health` reports liveness and never touches the database, so a database outage does not make a supervisor stop Vessel (R4). A readiness route, `GET /health/ready`, answers 200 only when the database answers, the schema revision and required tables match, and the Ghoul is operational. Otherwise it answers 503 with one reason in Problem Details format, and the body never contains the connection URL or a password. The check reads state only: it never enqueues a job and never restarts anything. [Vessel](../sepulcher/vessel/index.md#alive-and-ready)

### Runtime packages

For R3, the packages under `lychd` follow the responsibilities below. Introduce the remaining adapters as their callers are ported.

| Location | Responsibility |
| --- | --- |
| `domain/sandbox/` | The Vessel entry point for file and command tools. `paths/` holds the access policy, path checks, and guarded file operations. `execution/` checks commands and arguments, selects the runtime for the approved profile, and passes its limits to that runtime. These are the Restrictions enforced by Vessel. |
| `system/processes.py` | Native process operations. Resolve a checked command in the permitted executable locations, launch it with the chosen environment, collect output, and stop the managed job and its descendants. Add platform-specific modules when the native implementations need them. |
| `system/coffin/` | Translate the approved profile into the OS confinement used by the target process. A Coffin can wrap Vessel, a job, or both. [Coffin](../sepulcher/coffin.md#sandbox-modes) |
| `system/containers/` | Translate approved mounts and network access into container runtime operations. Managed service containers and dedicated job containers share this translation where their requirements match. [Tombs](../sepulcher/tombs.md#execution-modes) |
| `system/services/` | Register, start, stop, and inspect managed services such as Vessel, PostgreSQL, and Animators through their service manager and approved IDs. [Service integration](08-services.md#integration) |

Keep the command catalog and settings loading in `config/`. Put OS-specific file opening in `system/` when the domain needs a host primitive. Nexus reads the approved profile and reported runtime status for its Paths and Execution views. [Profile enforcement](../sepulcher/processes.md#service-and-job-profiles) · [Nexus Sandbox](../altar/nexus/sandbox/index.md)

The HTTP modules for Paths and Execution live under `domain/altar/nexus/sandbox/`. Each keeps its handlers and response schemas together. [Nexus Sandbox](../altar/nexus/sandbox/index.md)
