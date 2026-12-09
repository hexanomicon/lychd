---
title: Processes
description: Where jobs run, how Vessel and its launchers synchronize an approved profile, and how they stop a job and its descendants.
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

Vessel checks the file operations, tool calls, and credential routes it handles. The deployment writer derives mounts and network settings, the Coffin launcher translates rules for the OS running the command, and the proxy checks each request against the job’s [approved routes and operations](../covenants/40-proxy.md). Each receives the same approved profile revision and uses the path mapping for its execution environment. A job profile can narrow the service or container permissions the job inherits.

For example, the operator marks an input directory read-only once. Vessel rejects writes through its API, the container writer emits a read-only mount, and a selected Coffin grants the process tree read access to that directory at its mounted path.

When an approved rule changes, regenerate the affected settings before the next launch. Record the revision applied by each configured layer and report whether it is in effect. For an existing Vessel or Tomb, verify the restrictions on the running environment. A rewritten Quadlet takes effect only after the deployment has applied it. If a required restriction is stale, unsupported, or unverified, the launcher refuses the job under the [Security requirements](../covenants/09-security.md#requirements).

## Job lifetime

The launcher tracks the scope it creates when a job starts. When a timeout, cancellation, or a [revoked permission](#withdrawing-access) requires stopping the job, the launcher uses that scope to stop its processes and their descendants. A native launcher tracks an OS process scope. The container launcher can stop a Tomb dedicated to the job. A job inside the shared Vessel container has its own scope so that stopping it leaves unrelated jobs and services running.

The launcher confirms that the job scope has stopped before reporting success. If it cannot confirm the stop, it reports failure and keeps the job visible for operator action. Verify each supported launcher with a parent and descendant process. Cover timeout, cancellation, and revocation that requires a stop. Include a descendant that remains active after the parent exits. [Backend packages](../covenants/11-backend.md#runtime-packages)

The current Linux native launcher runs trusted catalog commands and verifies that their process group has stopped on completion or timeout. Tracking a running job for cancellation and revocation depends on the future job runtime. [Current execution support](../altar/nexus/sandbox/execution.md)

## Untrusted scripts

Run an untrusted script outside processes holding service secrets that the job lacks permission to access. A Tomb, a job Coffin, or both can enforce the approved profile. Keep those secrets out of the script’s environment and inherited handles. Deny access to their files and prevent the job and its descendants from inspecting the memory of services that hold them. Refuse launch if the selected mode cannot enforce this separation. [Credential access](../covenants/09-security.md#credential-access)

Keep Vessel’s Reactor credentials and open control connections out of delegated jobs. A job that needs a host operation must have its own [grant](../covenants/10-privilege.md#decision).

## Withdrawing access

When the operator revokes a permission, the proxy immediately rejects further requests that need it and closes sessions that still grant that access. A running job may continue if the launcher can verify that the revoked access is gone across its process tree. Otherwise, stop the job and its descendants. For example, a process may still hold an open file after its profile loses write access. Revoking permission to run the job itself stops the tree.
