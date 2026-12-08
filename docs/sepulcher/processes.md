---
title: Processes
description: Where jobs run, how Vessel and its launchers enforce an approved profile, and how running jobs lose revoked permissions.
icon: material/console-line
---

# :material-console-line: Processes

> _Write the rule once._

!!! summary "Introduction"
    The operator defines a job’s permissions once. Vessel, the container engine, and the sandbox each enforce the parts of that profile that apply to the job.

## Execution modes

Choose where the job runs and whether its process tree needs a [Coffin](coffin.md#sandbox-modes).

| Where the job runs | Without a job Coffin | With a job Coffin |
| --- | --- | --- |
| Native host | Direct host process | Host process under a Coffin profile |
| Vessel’s existing container | Process subject to the container’s mounts and network rules | Same container limits plus a Coffin profile |
| Dedicated [Tomb](tombs.md) | Process with the selected Tomb’s tools, mounts, and network access | Same Tomb environment plus a Coffin profile |

The recommended default runs delegated scripts in a sandbox. Use the job’s named profile, or the operator’s approved default if the job omits it. Refuse launch if the selected profile is missing or unapproved. A containerized Vessel also needs a [host-launch grant](../covenants/10-privilege.md#host-jobs) for the job and profile to run on the host.

## Service and job profiles

A direct child inherits [Vessel’s sandbox](../covenants/08-services.md#vessel-sandbox). A host launcher or container engine that starts the job separately must apply its approved profile at launch, even when the engine starts another process in Vessel’s existing container.

Vessel checks the file operations, tool calls, and credential routes it handles. The deployment writer derives mounts and network settings from the same policy. The Coffin launcher translates it for the OS running the command, and the proxy checks each request against the job’s [approved routes and operations](../covenants/40-proxy.md).

For example, the operator marks an input directory read-only once. Vessel rejects writes through its API, the container writer emits a read-only mount, and a selected Coffin grants the process tree read access to that directory at its mounted path.

When an approved rule changes, regenerate the affected settings before the next launch. If the job will run in an existing Vessel or Tomb, check the restrictions actually in force there. A rewritten Quadlet takes effect only after the deployment has applied it. The [Security requirements](../covenants/09-security.md#requirements) govern whether the job may start.

## Untrusted scripts

Run an untrusted script outside any process that holds a Portal key. A Tomb, a job Coffin, or both can enforce the approved profile. The launcher must keep the key out of the script’s environment and inherited handles, deny access to the credential file, and prevent the script and its descendants from inspecting the service’s memory. Refuse launch if the selected mode cannot enforce this separation.

Keep Vessel’s Reactor credentials and open control connections out of delegated jobs. A job that needs a host operation must have its own [grant](../covenants/10-privilege.md#decision).

## Withdrawing access

When the operator revokes a permission, the proxy immediately rejects further requests that need it and closes sessions that still grant that access. A running job may continue if the launcher can verify that the revoked access is gone across its process tree. Otherwise, stop the job and its descendants. For example, a process may still hold an open file after its profile loses write access. Revoking permission to run the job itself stops the tree.
