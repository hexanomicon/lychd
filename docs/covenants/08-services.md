---
title: Services
description: Which services Reactor manages in containers, how Vessel calls external endpoints, and where the host enforces deployment permissions.
icon: material/cube-outline
---

# :material-cube-outline: Services

> _The keeper stays awake while the Vessel sleeps._

!!! summary "Introduction"
    A deployment needs a way to start Vessel and switch local model servers even when Vessel is offline. An operator may also have an inference server or database running independently.

## Requirements

1. **Service ownership** — the deployment must distinguish services LychD manages from endpoints the operator supplies, including endpoints on the same host.
2. **On-demand startup** — a registered service can stay stopped until requested.
3. **Reactor availability** — Reactor must accept requests while Vessel and the container engine are stopped.
4. **Consistent permissions** — the operator defines access once per approved service or job profile. Each configured layer must enforce the rules that apply to it in the chosen execution environment.

## Decision

For R1, Reactor is the only persistent LychD service installed directly on the host. The installer, administrative CLI and Updater are host tools. On Linux, macOS and Windows, Reactor manages application services through the same container lifecycle. This keeps native inference software under its existing manager.

| Component | Lifecycle owner |
| --- | --- |
| Vessel, [queue workers](14-workers.md), managed PostgreSQL and Soulstones | Reactor controls each service through its approved container definition. |
| [Tether](39-vpn.md) and [Veil](43-ingress.md) | Reactor manages each as a separate optional container. A local deployment needs neither. |
| External PostgreSQL and [Portals](#model-servers) | The operator or provider starts, updates and recovers the service. |

The rule covers managed deployments. Development commands can still run from a source checkout. A short-lived [job](../sepulcher/processes.md#execution-modes) has its own execution profile.

### Model servers

A **Soulstone** is a managed inference container. Reactor can [switch conflicting Soulstones](../sepulcher/reactor.md#switching-soulstones) by service ID. The operator must choose an image and a backend that can use the available hardware.

A **Portal** connects to an independently managed model API on the same machine, on another node or at a hosted provider. For example, an operator can run a native MLX server on a Mac and point a Portal at it. Vessel can select a model by ID when the provider supports it. The server decides when to load or unload models. Reactor cannot stop that server or guarantee that it releases memory. If the endpoint is down, LychD reports it as unavailable. [Credential access](09-security.md#credential-access)

### Networking

Vessel uses `[server.database]` for PostgreSQL and the Animator Rune’s `base_url` for inference. Addresses must resolve from the calling container.

| Destination | Address used by Vessel |
| --- | --- |
| Managed PostgreSQL or Soulstone | On a shared private network with DNS, use the service alias and container port, such as `postgres:5432` or `http://soulstone-a:8000`. Neither requires a published host port. |
| External service on the host | Use a reachable host address, for example `http://host.containers.internal:8000/v1` for a local Portal. Verify the route from the container on each [platform](../deployments/platform-differences.md). |
| External service on another machine | Use the configured endpoint over an approved network connection. |

Replacing Vessel leaves the database in place if its endpoint stays reachable. Moving the database has separate [storage requirements](13-layout.md#shared-layout). [Network access](09-security.md#network-access)

### Vessel sandbox

When the operator selects a service-wide Coffin, the launcher applies its profile inside the Vessel container. If the required profile cannot be enforced, Vessel stays stopped and the launcher reports an error. Individual jobs can have their own [Coffin profile](../sepulcher/coffin.md#sandbox-modes).

For R4, Vessel applies the profile to the file and tool operations it handles. The deployment writer derives mounts and network settings from that profile. A selected Coffin translates its rules for the OS that executes the process. A service can use both layers. A job can further restrict the access it inherits. [Execution modes](../sepulcher/processes.md#execution-modes)

For example, if the operator excludes a private directory, Vessel must refuse requests for files inside it. A container that enforces the exclusion must also keep that directory inaccessible through any mounted parent. A selected Coffin must enforce the exclusion at the path visible to its process. When the rule changes, apply the affected settings and verify the effective access before starting work under the new profile. If the selected setup cannot enforce a required rule, refuse the launch and report which rule failed. [Running jobs and revocation](../sepulcher/processes.md#withdrawing-access)

### Integration

For R3, the installer registers Reactor with the host service manager. For R2, each managed service container receives its own service ID and launch definition. The operator chooses when Reactor starts and whether it [starts Vessel immediately or on request](../sepulcher/reactor.md#starting-vessel).

The installer’s registration interface installs service definitions and configures autostart separately. Reactor uses a separate runtime interface to start, stop, and inspect each service by ID with [delegated permissions](10-privilege.md#decision). Both interfaces have adapters for the [service manager](../deployments/platform-differences.md) that owns the component.

A dedicated [Tomb](../sepulcher/tombs.md) follows its job’s lifecycle. The job and service launchers can share the translation of mounts and networking. A job inside Vessel’s existing container has its own execution scope under the existing container limits. [Job lifetime](../sepulcher/processes.md#job-lifetime) · [Backend packages](11-backend.md#runtime-packages)

The default deployment uses rootless Podman Quadlets. On Linux, the host’s systemd owns the units. On macOS and Windows, one systemd instance in the running Podman Machine can supervise multiple containers. The workload images do not need their own systemd. The host Reactor coordinates [model switches](../sepulcher/reactor.md#switching-soulstones). [Quadlet](https://docs.podman.io/en/latest/markdown/podman-systemd.unit.5.html) · [Podman Machine](https://docs.podman.io/en/latest/markdown/podman-machine-init.1.html)

### Deployment definitions

The host deployment writer produces a deployment definition for each managed service container from an operator-approved copy of its Rune. It records a stable service ID, image reference, arguments, ports, and mounts. Updates to a writable Codex take effect for Vessel when it reloads settings. Updating the installed service definition uses the host approval path. The Containerfile describes how to build the image. [Configuration modes](12-configuration.md#configuration-modes)

Pin the approved image digest and obtain fresh approval before changing it. For a service that cannot read a Portal key, the operator may instead approve [automatic image updates](https://docs.podman.io/en/latest/markdown/podman-auto-update.1.html) from a specific registry, repository, and tag. Changes to the command, mounts, or permissions still require [human approval](25-hitl.md).

The first deployment writer renders Quadlets. A future Compose writer could group the same service definitions in a Compose project. The writer must report any required setting its target cannot enforce before installation, unless Reactor enforces it itself.

When the installer registers generated files, it protects both the files and the executables they reference from replacement by Vessel.

## Open questions

- How should the installer register and remove Reactor through launchd on macOS and Task Scheduler or the Service Control Manager on Windows?
- If a managed container is requested before login, which account can start the intended Podman Machine and access its volumes? Reactor must report when the VM is unavailable.
