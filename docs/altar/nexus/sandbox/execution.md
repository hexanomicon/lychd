---
title: Execution
description: Which commands a service or job can run, where they run, and which limits apply.
icon: material/console-network-outline
---

# :material-console-network-outline: Execution

> _A command runs within the limits of its grant._

!!! summary "Introduction"
    Execution shows the configured placement, confinement, limits, and command catalog. `GET /nexus/sandbox/execution` requires the [Nexus operator token](../index.md#sandbox-api).

`[execution]` defaults to an empty command allowlist and requests Coffin. The current native launcher supports trusted `echo`, `pwd`, and `true` jobs on Linux when the profile explicitly selects `mode = "native"` and `sandbox = "none"`. A job receives a timeout and a maximum number of captured bytes per output stream. The launcher checks its process group before returning.

Coffin, Tomb and jobs inside a Vessel container depend on future adapters. A configured launcher that the implementation cannot provide is **Unavailable**. A supported launcher is **Unverified** until the runtime can report evidence for an actual job. [Execution modes](../../../sepulcher/processes.md#execution-modes) · [Job lifetime](../../../sepulcher/processes.md#job-lifetime)
