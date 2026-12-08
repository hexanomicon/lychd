---
title: Security
description: How the host protects Reactor, limits access to services and credentials, and enforces job permissions, including optional SELinux confinement.
icon: material/shield-lock-outline
---

# :material-shield-lock-outline: Security

> _Guard what the host will execute._

!!! summary "Introduction"
    Vessel may need to edit code, launch jobs, and call authenticated Portals. A compromised Vessel could read the operator’s credentials or change what Reactor runs.

## Requirements

- **Protected deployment** — Vessel must be unable to modify or replace Reactor, ReactorUpdater, their dependencies, service definitions, configuration or grants.
- **Portal credentials** — a trusted Vessel may hold the key directly if untrusted jobs are isolated from it. When the key must also stay private from Vessel, only the trusted proxy receives it. Its callers must be unable to read the key or change where the proxy sends it.
- **Human approval** — only the trusted updater may activate changes to Reactor or the active Codex, including Rune launch definitions, after [the operator approves the revision](25-hitl.md#decision).
- **Job permissions** — each layer enforces its part of the same approved [job profile](../sepulcher/processes.md#service-and-job-profiles). A job may narrow its grants. Refuse launch if a required restriction is stale, unsupported, or cannot be verified where the job will run.
- **Revocation** — withdrawing a grant must also remove that access from [running jobs and their descendants](../sepulcher/processes.md#withdrawing-access).

## Decision

Reactor loads code and dependencies only from its [protected installation](13-layout.md#protected-installation). Use separate OS identities and permissions, or a sandbox, to restrict what Vessel can write and which host control endpoints it can reach. An unsandboxed Vessel running as the operator can exercise that account’s service-manager and updater permissions. To protect Reactor in that mode, keep those rights with a separate identity. Vessel requests approved operations through the [Reactor endpoint](10-privilege.md#decision).

### SELinux

SELinux can further restrict Linux processes and containers. If a profile relies on it, verify that the kernel is in `Enforcing` mode and that SELinux enforces the required rules for the workload’s domain. In `Permissive` mode, SELinux only logs violations. [SELinux modes](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/7/html/selinux_users_and_administrators_guide/sect-security-enhanced_linux-introduction-selinux_modes)

### Network access

Keep PostgreSQL and Soulstone ports off the LAN unless the operator chooses to expose them. Other local processes can reach a host loopback listener. Configure PostgreSQL to authenticate Vessel’s database role from the expected connection source in `pg_hba.conf`. [PostgreSQL client authentication](https://www.postgresql.org/docs/current/auth-pg-hba-conf.html)

Vessel’s sandbox profile allows the [service connections](08-services.md#networking) it needs. A delegated job may connect to a service only if its own approved profile permits it.

### Credential access

The operator can replace a [credential file](13-layout.md#protected-installation) during rotation. Grant read access only to the services that need it. A read-only mount prevents writes but lets the recipient read the value.

With direct Portal access, the trusted Vessel process holds the key. `SecretStr` masks the value when printed, but code loaded into that process can retrieve it. Keep the key out of prompts, tool results, errors, and logs. File tools must deny reads of the token file. [Run untrusted scripts separately](../sepulcher/processes.md#untrusted-scripts) and [require human approval for updates to code that can read the key](25-hitl.md#decision).

For sensitive keys or a Vessel that modifies its own code, we recommend a [Coffin around the whole Vessel](../sepulcher/coffin.md#sandbox-modes) and a separate credential proxy. Vessel’s profile must deny it access to the key and to the proxy’s process memory. An unsandboxed native Vessel inherits the operator’s file permissions when it runs under that account. A separate service identity with OS-enforced access restrictions can also isolate the key.

For a protected Portal, keep the token outside Vessel’s readable paths and environment. Podman can deliver a secret as a file or environment variable. Docker Compose mounts a secret for the services granted access, and Docker Swarm grants secrets to selected services. If the proxy runs in a container, grant the secret only to that service. [Podman secrets](https://docs.podman.io/en/latest/markdown/podman-run.1.html#secret-secret-opt-opt) · [Compose secrets](https://docs.docker.com/compose/how-tos/use-secrets/) · [Swarm secrets](https://docs.docker.com/engine/swarm/secrets/)

A compromised caller can still use any [operation its proxy grant permits](40-proxy.md#decision), including calls that spend provider credit.

## Open questions

- Which credential stores should a machine service support before anyone logs in?
- When restoring on a new host or under a different account, how does the operator recover or rotate the credentials needed to open the [restored database](07-snapshots.md#decision)?
