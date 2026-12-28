---
title: Ghouls
description: What a Ghoul is, how it differs from HTTP, when it may claim jobs, what happens when it crashes, and how a Core replacement drains it. Answers the questions about LychD's background worker process.
icon: material/robot-dead
---

# :material-robot-dead: Ghouls

> _The queue outlives the worker._

!!! summary "Introduction"
    A Ghoul is a Vessel background worker. It claims queued jobs from PostgreSQL and runs them, one at a time by default. It is a separate process from HTTP, and Vessel supervises both.

!!! note "Design draft"
    This page records the design for issue #19. Nothing here is built yet.

## One Ghoul, one supervisor

The long-running Vessel container starts HTTP and one Ghoul under the same supervisor. Starting more HTTP processes never adds job consumers, and the number of jobs a Ghoul runs at once is its own setting. [Workers covenant](../../covenants/14-workers.md#decision)

LychD keeps the queue's `external` placement and runs the Litestar worker command as its own process. The library's built-in `server` placement starts the worker before the socket opens, can leave it on old code after a reload, and lets a worker crash stop HTTP with exit code 0.

## When a Ghoul may work

The Ghoul claims no job until the supervisor has confirmed that this release owns the HTTP listener and the runtime database role can use the database. Process startup and permission to claim work are separate events. If HTTP never binds or the schema check fails, queued jobs stay untouched.

## When a Ghoul fails

| Event | Result |
| --- | --- |
| A job raises an error | The job fails or retries by its own settings. The Ghoul takes the next job. |
| The Ghoul process crashes | HTTP keeps serving and readiness reports 503. The supervisor restarts the Ghoul after a pause that doubles up to 30 seconds, and skips migration. After more than five crashes within five minutes it stops trying, and the operator restarts Vessel. |
| The database stops responding | Readiness reports 503, new work pauses and the Ghoul resumes when the database returns. |
| A hard crash leaves a job marked running | Startup detects the abandoned job and retries only when that is safe. |

A job with an effect outside the database, such as sending a message, needs a stable key so a retry cannot repeat the effect, or it pauses when the outcome is unknown.

## Replacing Core

Replacing Core stops every old HTTP process and Ghoul first, even when the schema stays the same. Vessel stops taking new work and lets active jobs finish within a deadline. If the deadline passes, the upgrade is deferred and the blocking job is reported. Queued jobs stay in PostgreSQL, and the new release must be able to read their stored inputs.

## Open questions

- How long may a replacement wait for active jobs, and does a job's own timeout matter more than the container's forced stop?
- Does the Ghoul need a database role of its own, or does it share the runtime role with HTTP?
- Which jobs need a stable key before real jobs exist? The only job today is a diagnostic probe.
