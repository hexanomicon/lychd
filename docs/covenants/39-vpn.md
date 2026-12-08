---
title: VPN
description: Why LychD manages private WireGuard connections in a native helper and how it limits peer access to individual services.
icon: material/lan-connect
---

# :material-lan-connect: VPN

> _Open a path to one door._

!!! summary "Introduction"
    An operator may want to reach a LychD service from a second device while keeping the tunnel private to LychD.

## Requirements

- **Service access** — the operator chooses which peer may reach which service. The service authenticates and authorizes the application caller.
- **Local scope** — tunnel routes belong to LychD. Other host applications keep using the host’s existing routes and DNS.

## Decision

Use WireGuard through Tether, a native userspace helper on the host. It owns the tunnel even when Vessel runs in a container. Keep peer configuration and routing in the helper. Vessel needs access only to the selected service connection. See [Tether](../sepulcher/aspects/tether.md#open-questions) for the open integration questions.
