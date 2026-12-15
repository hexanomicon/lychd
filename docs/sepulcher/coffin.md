---
title: Coffin
description: What a Coffin restricts when it wraps Vessel, a job, or both, and which sandbox backends need verification.
icon: material/coffin
---

# :material-coffin: Coffin

> _The child inherits the boundary._

!!! summary "Introduction"
    A Coffin starts a process under an OS-enforced sandbox profile. The operator can apply one to the whole Vessel service, to an individual job, or to both.

## Sandbox modes

The Vessel container’s OS identity, mounts and network limits apply in every row. The table shows the additional restrictions a Coffin can enforce.

| Coffin around | What Vessel can do | What a job started directly by Vessel can do |
| --- | --- | --- |
| Neither | Use the access granted to the service. | Inherit the service’s access. |
| Job only | Use the access granted to the service. | Run within a narrower job profile, for example with read-only workspace access. |
| Vessel only | Run within the service profile, even if Vessel itself is compromised. | Inherit that same boundary. |
| Both | Run within the service profile. | Use only what both profiles allow. Vessel can write to the workspace while a job can read just one input directory. |

A job started by a separate launcher follows the [launch rules in Processes](processes.md#service-and-job-profiles).

## Backends to evaluate

Select the backend for the OS that executes the command. A Linux container on macOS or Windows needs a Linux backend. For each candidate, test the command and a child process with the intended profile. Both must be able to read their dependencies and use the permitted workspace. Verify that the profile blocks writes to protected files and connections to denied destinations.

| Execution environment | Candidate | What needs verification |
| --- | --- | --- |
| Linux | [nono](https://nono.sh/os-sandbox) with Landlock, or [bubblewrap](https://github.com/containers/bubblewrap) | Check the required kernel features and test the profile inside the intended container image under its outer policy. |
| macOS native | [nono](https://nono.sh/os-sandbox) with Seatbelt | A proxy-only Seatbelt profile must let the command and its children reach the approved proxy. |
| Windows native | [MXC ProcessContainer](https://learn.microsoft.com/en-us/windows/apps/develop/mxc/platform-support) or an [AppContainer launcher](https://learn.microsoft.com/en-us/windows/win32/secauthz/implementing-an-appcontainer) | Test the installed CLI tool and its dependencies on each supported Windows build. MXC ProcessContainer runs it without a container image or guest VM. |

On Windows, LychD supplies the [credential proxy](../covenants/40-proxy.md). Test that a proxy-only process and its child can reach that proxy while direct internet and unintended private-network access stay blocked. Microsoft’s documented configuration also allows private-network ingress. A profile that forbids ingress needs a verified way to enforce it. [MXC proxy policy](https://learn.microsoft.com/en-us/windows/apps/develop/mxc/examples)

For jobs that require a separate kernel, a VM-backed sandbox is another candidate.
