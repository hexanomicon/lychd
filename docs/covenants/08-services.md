---
title: Services
description: Native and container runtimes, how Vessel connects to PostgreSQL and Soulstones, and how Reactor manages services.
icon: material/cube-outline
---

# :material-cube-outline: Services

> _Each vessel takes its own form._

!!! summary "Introduction"
    A deployment may mix native services and containers. Model switching and Vessel startup must still work while Vessel is offline.

## Requirements

- **Runtime choice** — the operator can choose a runtime for each managed workload.
- **On-demand startup** — a registered service can stay stopped until requested.
- **Reactor availability** — Reactor must accept requests while Vessel and the container engine are stopped.

## Decision

Choose native or container execution separately for Vessel, PostgreSQL, and each Soulstone Animator. The Linux default for Vessel is a rootless container. Switching Vessel leaves the database in place if its endpoint stays reachable. To move PostgreSQL itself, see [Layout](13-layout.md#shared-layout).

### Networking

Vessel connects directly to PostgreSQL and to each Soulstone’s model API. Set the database `host` and `port` or `url` under `[server.database]`. Set each Soulstone Rune’s `base_url` to an address reachable from Vessel. One Vessel can use native and containerized Soulstones side by side.

| Vessel | PostgreSQL or Soulstone on the same machine | Address used by Vessel |
| --- | --- | --- |
| Native | Native | Host loopback, e.g. `127.0.0.1:5432`. |
| Native | Container | Publish the service port on host loopback. With `-p 127.0.0.1:15432:5432`, Vessel connects to `127.0.0.1:15432`. |
| Container | Native | Use the host address reachable from Vessel’s network, e.g. `http://host.containers.internal:8000`. The service must accept connections over that route. |
| Container | Container | On a shared Podman network with DNS, use the service alias and container port, e.g. `postgres:5432` or `http://soulstone-a:8000`. No host port is needed. |

When PostgreSQL or a Soulstone runs in a container, configure it to listen on the container’s network interface. See [Differences](../deployments/platform-differences.md) for the route across Podman Machine and [Security](09-security.md#network-access) for access rules.

### Vessel sandbox

To sandbox the entire service, launch Vessel under a Coffin wherever it runs, on the host or inside its container. Leave Vessel stopped and report an error if the launcher cannot enforce its profile. Individual jobs can have their own [Coffin profile](../sepulcher/coffin.md#sandbox-modes).

### Integration

Register Reactor on the host so the OS can start it while Vessel and the container engine are down. Register Vessel, managed PostgreSQL, and each managed Soulstone with its own service ID and launch definition. They can stay stopped until requested. The operator chooses when Reactor starts and whether it [starts Vessel immediately or on request](../sepulcher/reactor.md#starting-vessel).

The installer uses a registration interface to install service definitions and configure autostart. Reactor uses a separate runtime interface to start, stop, and inspect each service by ID with [delegated permissions](10-privilege.md#decision). Both interfaces have adapters for the [service manager](../deployments/platform-differences.md) that owns the component.

Prefer Podman Quadlets for managed containers. On Linux, the host’s systemd owns the units. On macOS and Windows, one systemd instance in the running Podman Machine can supervise multiple containers. The workload images do not need their own systemd. The host Reactor coordinates [switches across service managers](../sepulcher/reactor.md#switching-soulstones). [Quadlet](https://docs.podman.io/en/latest/markdown/podman-systemd.unit.5.html) · [Podman Machine](https://docs.podman.io/en/latest/markdown/podman-machine-init.1.html)

### Deployment definitions

The loader reads approved Runes from the active Codex and produces a deployment definition for each managed container. It records a stable service ID, image reference, arguments, ports, and mounts. The Containerfile describes how to build the image. The installer registers native services through the host adapter.

Pin the approved image digest and obtain fresh approval before changing it. For a service that cannot read a Portal key, the operator may instead approve [automatic image updates](https://docs.podman.io/en/latest/markdown/podman-auto-update.1.html) from a specific registry, repository, and tag. Changes to the command, mounts, or permissions still require [human approval](25-hitl.md).

The first deployment writer renders Quadlets. A future Compose writer could group the same service definitions in a Compose project. The writer must report any required setting its target cannot enforce before installation, unless Reactor enforces it itself.

When the installer registers generated files, it protects both the files and the executables they reference from replacement by Vessel.

## Open questions

- How should the installer register and remove launchd jobs on macOS and logon tasks or Service Control Manager (SCM) services on Windows? Verify which account owns each definition and what rights Reactor needs to control it.
- If a managed container is requested before login, which account can start the intended Podman Machine and access its volumes? Reactor must report when the VM is unavailable.
