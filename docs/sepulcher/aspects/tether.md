---
title: Tether
description: How a device reaches a private service and how to verify overlapping VPN routes, revocation and host networking.
icon: material/shield-link-variant-outline
---

# :material-shield-link-variant-outline: Tether

> _A thread drawn taut between two distant thresholds._

!!! summary "Introduction"
    [Tether](../../covenants/39-vpn.md) gives approved devices a private path to a LychD service. For example, an operator admits a laptop to Altar. The laptop’s WireGuard key identifies the peer. Altar signs in the user.

## Overlapping addresses

Two private networks can both offer a service at `10.0.0.2:8000`. Vessel selects a named service on a particular network. Tether opens the connection inside that network. A client outside LychD that joins both networks needs its own way to distinguish identical destinations.

## Open questions

The following checks still need a working deployment.

- Can two networks serve different responses at the same name, IP and port throughout reconnects, connection reuse and failure of one network?
- Can Tether revoke a single service during a stream and preserve unrelated streams? What happens if Tether restarts during revocation?
- Can a separate device reach each published UDP port on Linux, macOS and Windows, including after sleep or a Podman Machine restart? [Platform differences](../../deployments/platform-differences.md)
