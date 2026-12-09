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

1. **Service access** — the operator chooses which peer may reach which service. The service authenticates and authorizes the application caller.
2. **Local scope** — tunnel routes belong to LychD. Other host applications keep using the host’s existing routes and DNS.

## Decision

Tether runs on the host as a native userspace WireGuard helper. It meets R2 by keeping peer configuration and tunnel routes local to the helper. Tether owns the tunnel even when Vessel runs in a container.

Under R1, Tether identifies the peer by its WireGuard key and binds it to the selected service connection. Vessel needs access only to that connection. See [Tether](../sepulcher/aspects/tether.md#open-questions) for the open integration questions.
