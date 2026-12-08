---
title: Tombs
description: Specialized execution containers for jobs that need their own tools, dependencies, or isolation.
icon: material/safe-square-outline
---

# :material-safe-square-outline: Tombs

> _Choose the room for the work._

!!! summary "Introduction"
    A Tomb is a container dedicated to running jobs. A deployment can offer several Tombs with different tools and dependencies. For example, two build jobs can select different compiler versions without installing either compiler in Vessel.

## Execution modes

A job selects the Tomb with the environment it needs. The Tomb’s mounts determine which host files the job can see, and its network rules govern which services it can reach. The launcher can add a Coffin when one job needs tighter restrictions than the Tomb provides. Compare all six [job execution modes](processes.md#execution-modes).
