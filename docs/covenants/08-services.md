---
title: Services
description: Native and container runtimes, how service and job permissions carry across execution layers, and how Reactor manages services.
icon: material/cube-outline
---

# :material-cube-outline: Services

> _Each vessel takes its own form._

!!! summary "Introduction"
    A deployment may mix native services and containers. Model switching and Vessel startup must still work while Vessel is offline.

## Requirements

1. **Runtime choice** — the operator can choose a runtime for each managed workload.
2. **On-demand startup** — a registered service can stay stopped until requested.
3. **Reactor availability** — Reactor must accept requests while Vessel and the container engine are stopped.
4. **Consistent permissions** — the operator defines access once per approved service or job profile. Each configured layer must enforce the rules that apply to it in the chosen execution environment.

## Decision

For R1, each Soulstone Animator can run natively or in a container. Vessel and PostgreSQL always run in containers, rootless Podman on Linux, including during development. To move PostgreSQL itself, see [Layout](13-layout.md#shared-layout).

### Networking

Vessel connects directly to PostgreSQL and to each Soulstone’s model API. Set the database `host` and `port` or `url` under `[server.database]`. Set each Soulstone Rune’s `base_url` to an address reachable from Vessel. One Vessel can use native and containerized Soulstones side by side.

| Vessel | PostgreSQL or Soulstone on the same machine | Address used by Vessel |
| --- | --- | --- |
| Container | Native | Use the host address reachable from Vessel’s network, e.g. `http://host.containers.internal:8000`. The service must accept connections over that route. |
| Container | Container | On a shared Podman network with DNS, use the service alias and container port, e.g. `postgres:5432` or `http://soulstone-a:8000`. No host port is needed. |

When PostgreSQL or a Soulstone runs in a container, configure it to listen on the container’s network interface. See [Differences](../deployments/platform-differences.md) for the route across Podman Machine and [Security](09-security.md#network-access) for access rules.

### Vessel sandbox

To sandbox the entire service, launch Vessel under a Coffin wherever it runs, on the host or inside its container. Leave Vessel stopped and report an error if the launcher cannot enforce its profile. Individual jobs can have their own [Coffin profile](../sepulcher/coffin.md#sandbox-modes).

For R4, Vessel applies the profile to the file and tool operations it handles. For a container, the deployment writer derives mounts and network settings from that profile. A selected Coffin translates its rules for the OS that executes the process. A service can use both layers. A job can further restrict the access it inherits. [Execution modes](../sepulcher/processes.md#execution-modes)

For example, if the operator excludes a private directory, Vessel must refuse requests for files inside it. A container that enforces the exclusion must also keep that directory inaccessible through any mounted parent. A selected Coffin must enforce the exclusion at the path visible to its process. When the rule changes, apply the affected settings and verify the effective access before starting work under the new profile. If the selected setup cannot enforce a required rule, refuse the launch and report which rule failed. [Running jobs and revocation](../sepulcher/processes.md#withdrawing-access)

### Integration

The installer registers Reactor as a host service for R3. For R2, it assigns Vessel, managed PostgreSQL, and each managed Soulstone their own service ID and launch definition. The operator chooses when Reactor starts and whether it [starts Vessel immediately or on request](../sepulcher/reactor.md#starting-vessel).

The installer’s registration interface installs service definitions and configures autostart separately. Reactor uses a separate runtime interface to start, stop, and inspect each service by ID with [delegated permissions](10-privilege.md#decision). Both interfaces have adapters for the [service manager](../deployments/platform-differences.md) that owns the component.

Managed containers for Vessel, PostgreSQL, and Animators follow this service lifecycle. A dedicated [Tomb](../sepulcher/tombs.md) follows its job’s lifecycle. Their adapters can share the translation of mounts and networking. A job inside Vessel’s existing container has its own execution scope under the existing container limits. [Job lifetime](../sepulcher/processes.md#job-lifetime) · [Backend packages](11-backend.md#runtime-packages)

Prefer Podman Quadlets for managed containers. On Linux, the host’s systemd owns the units. On macOS and Windows, one systemd instance in the running Podman Machine can supervise multiple containers. The workload images do not need their own systemd. The host Reactor coordinates [switches across service managers](../sepulcher/reactor.md#switching-soulstones). [Quadlet](https://docs.podman.io/en/latest/markdown/podman-systemd.unit.5.html) · [Podman Machine](https://docs.podman.io/en/latest/markdown/podman-machine-init.1.html)

### Vessel image

The Containerfile builds one image for Vessel for R1, on the machine that runs it. Its base image is pinned by digest, and a builder stage installs the locked dependencies with the `server` extra so the final stage carries no build tools. The image holds no secret and no `lychd.toml`, and it must start without any outside network access, and it includes the license and the third-party notices of the packages it ships.

The image sets a numeric non-root user so a plain container run works, and the deployment definition maps the host user over it. Vessel rejects UID 0. The image cannot rely on a home directory or a writable application directory. The deployment definition references the approved output digest of the local image and never pulls at startup, so a missing image fails with a clear message.

The deployment definition publishes `server.port` on host loopback and mounts the Codex read-only. Credentials arrive as files. One image runs both the long-running Vessel and the short-lived preparation step through different commands, so the code and its migrations always match. [Vessel](../sepulcher/vessel/index.md#starting)

### Deployment definitions

The host deployment writer produces a deployment definition for each managed container from an operator-approved copy of its Rune. It records a stable service ID, image reference, arguments, ports, and mounts. Updates to a writable Codex take effect for Vessel when it reloads settings. Updating the installed service definition uses the host approval path. The Containerfile describes how to build the image. The installer registers native services through the host adapter. [Configuration modes](12-configuration.md#configuration-modes)

Pin the approved image digest and obtain fresh approval before changing it. For a service that cannot read a Portal key, the operator may instead approve [automatic image updates](https://docs.podman.io/en/latest/markdown/podman-auto-update.1.html) from a specific registry, repository, and tag. Changes to the command, mounts, or permissions still require [human approval](25-hitl.md).

The first deployment writer renders Quadlets. A future Compose writer could group the same service definitions in a Compose project. The writer must report any required setting its target cannot enforce before installation, unless Reactor enforces it itself. [Binding](../sepulcher/extensions/runes.md#binding)

When the installer registers generated files, it protects both the files and the executables they reference from replacement by Vessel.

## Open questions

- How should the installer register and remove launchd jobs on macOS and logon tasks or Service Control Manager (SCM) services on Windows? Verify which account owns each definition and what rights Reactor needs to control it.
- If a managed container is requested before login, which account can start the intended Podman Machine and access its volumes? Reactor must report when the VM is unavailable.
