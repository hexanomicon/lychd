---
title: Sandbox
description: How Nexus groups file permissions and command execution settings for a service or job.
icon: material/layers-triple-outline
---

# :material-layers-triple-outline: Sandbox

> _Set the boundary once._

!!! summary "Introduction"
    In the Nexus design, the operator defines permissions once per service or job profile. [Paths](paths.md) covers the files and directories the workload can read or write. [Execution](execution.md) covers permitted commands, the environment they run in, and their limits.

For the selected workload, show which layers are configured and which are verified for the active profile revision.

| Layer | What the operator can inspect |
| --- | --- |
| **Restrictions** | The paths, commands, and limits Vessel checks for the operations it handles. |
| **Coffin** | The OS sandbox profile applied to Vessel, a job, or both. [Coffin](../../../sepulcher/coffin.md#sandbox-modes) |
| **Container** | Mounts and network settings from the execution environment, including Vessel’s shared container or a dedicated Tomb. [Execution modes](../../../sepulcher/processes.md#execution-modes) |

An approved edit can be waiting for the runtime to apply it. Show the effective state from the launcher and mark a layer **Unverified** when its enforcement has not been confirmed. [Profile enforcement](../../../sepulcher/processes.md#service-and-job-profiles)
