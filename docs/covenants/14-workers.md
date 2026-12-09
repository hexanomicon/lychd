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

## Decision

`litestar-queues` stores jobs in the server’s PostgreSQL database through `asyncpg` (R1). A separate worker runs one job at a time by default (R2). The limit applies per worker process.

Jobs that need stored records carry their IDs so the worker can load them with its own database session. The `worker-probe` command verifies R1 by reading the stored result after the worker exits.
