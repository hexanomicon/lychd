---
title: Paths
description: Which files and directories a service or job can read or write.
icon: material/folder-cog-outline
---

# :material-folder-cog-outline: Paths

> _Only open the doors marked for the task._

!!! summary "Introduction"
    Paths shows the source directories configured for the Vessel instance. `library_sources` requests read-only access and `work_sources` requests read-write access. [Profiles and enforcement](../../../sepulcher/processes.md#service-and-job-profiles)

The operator can inspect these settings through `GET /nexus/sandbox/paths`. The directory picker at `GET /nexus/sandbox/paths/browse` lists metadata for an absolute directory or a path beginning with `~` as seen by Vessel. Both endpoints require the [Nexus operator token](../index.md#sandbox-api).

The first API is read-only. Adding or removing a grant currently requires editing the configuration through the host and restarting Vessel. [Planned edits and approval](../../../covenants/12-configuration.md#paths-api-port)
