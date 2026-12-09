---
title: Privilege
description: How Vessel requests host operations and how Reactor limits what a compromised Vessel can do.
icon: material/transfer-up
---

# :material-transfer-up: Privilege Escalation

> _Least privilege._

!!! summary "Introduction"
    Vessel may need to switch a host model or run a job outside its container. A compromised Vessel could use either operation to change what runs on the host.

## Requirements

1. **Caller identity** — Reactor must authenticate the caller, including when a container connects through a VM proxy.
2. **Scoped authority** — each request requires permission for the operation and every affected target. Activating one Soulstone may also stop another.

## Decision

Run Reactor under an unprivileged account with delegated rights to start, stop, and inspect its services. Where an operation requires elevation, limit the privileged helper to that operation.

For R1, Vessel uses a dedicated Reactor endpoint over a protected Unix socket or Windows named pipe for local calls. A VM proxy must relay end-to-end client authentication. A shared OS account or proxy address alone cannot distinguish callers, so the [client identification mechanism](#open-questions) remains open in those cases. A compromised Vessel can still request every operation granted to it. Keep the engine socket and service-manager credentials out of Vessel.

### Model activation

Vessel can query state or request activation by Soulstone ID. Reactor resolves the executable, arguments and mounts from protected host configuration and checks R2 before switching. Interrupting active work requires a separate force grant for the affected models. By default, only the local operator can force a switch.

If the connection drops during a [switch](../sepulcher/reactor.md#switching-soulstones), Vessel queries the model’s state to decide whether to repeat the request.

### Host jobs

A containerized Vessel may request a native host job by ID. To enforce R2, Reactor resolves the [execution profile](../sepulcher/processes.md) and checks that the caller has a host-launch grant for that exact job and profile. Running on the host without a Coffin requires explicit permission in the profile.

The host launcher uses the approved executable, scripts, and arguments from the protected deployment. Vessel cannot override them in the request or replace the files they reference. The job runs with its own execution rights and inherits no Reactor credentials, control handles, or service-management permissions.

### Changes to Reactor

Reactor rejects operations outside its defined interface. Existing grants allow automatic activation. Changes to Reactor or its grants require [human approval](25-hitl.md).

## Open questions

How should a native or containerized client prove its identity to Reactor when another process runs under the same account, or when Podman Machine relays the connection?
