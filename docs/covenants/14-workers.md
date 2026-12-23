---
title: Workers
description: Why LychD stores background jobs in PostgreSQL and runs its worker separately from the web server.
icon: material/excavator
---

# :material-excavator: Workers

> _The queue outlives the worker._

!!! summary "Introduction"
    Background jobs can outlast the HTTP requests that submit them.

## Requirements

1. **Storage** — queued jobs must survive a restart without a separate broker service.
2. **Concurrency** — adding HTTP processes must leave job concurrency unchanged.
3. **Safe start** — the Ghoul must not take jobs until the database accepts connections, its schema is current and this release serves HTTP.

## Decision

`litestar-queues` stores jobs in the server’s PostgreSQL database through `asyncpg` (R1). A separate worker runs one job at a time by default (R2). The limit applies per worker process.

Jobs that need stored records carry their IDs so the worker can load them with its own database session. The `worker-probe` command verifies R1 by reading the stored result after the worker exits.

### Starting the Ghoul

Vessel owns migrations and its worker, called the Ghoul. An ordinary start makes Vessel check the schema with the runtime credentials, then start HTTP, then the Ghoul (R3). It never migrates. Nobody runs a queue command by hand.

On a fresh cluster, a one-shot migration job from the Vessel image applies the initial migrations with the table owner credentials, and only that job holds them. A schema mismatch at a normal start never starts it. The long-running container then starts HTTP and a separate Ghoul process under one supervisor, and the Ghoul claims no job until this release owns the HTTP listener and the database works. A crashed Ghoul restarts with a retry limit while HTTP keeps serving. [Ghouls](../sepulcher/vessel/ghouls.md)
