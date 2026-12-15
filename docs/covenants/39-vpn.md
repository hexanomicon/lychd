---
title: VPN
description: How Tether offers and joins private WireGuard networks, limits each peer to approved services and handles overlapping addresses.
icon: material/lan-connect
---

# :material-lan-connect: VPN

> _Open a path to one door._

!!! summary "Introduction"
    An operator may offer a LychD service to several devices and connect to other installations at the same time. Independent networks can assign the same private address to different machines.

## Requirements

1. **Service access** — the operator chooses which peer may reach which service. The service authenticates and authorizes the application caller.
2. **Local scope** — tunnel routes belong to LychD. Other host applications keep using the host’s existing routes and DNS.
3. **Independent networks** — simultaneous connections must reach the selected service even when addresses, ports and names coincide. Revoking one grant must leave unrelated connections intact.

## Decision

[Tether](../sepulcher/aspects/tether.md) is an optional [managed container](08-services.md#decision) running userspace WireGuard. It can offer multiple networks and join multiple external networks. Private service access works independently of [Veil](43-ingress.md).

For R1, each device has its own WireGuard key pair. Tether binds the authenticated peer and network to an approved service. A peer allowed to reach one application must not gain access to other routes through a shared HTTP listener. The receiving service still checks the caller’s permissions. Revocation must block new connections and close active streams for that grant. A restart must not restore revoked access.

For R2 and R3, each network has its own WireGuard device, local key, routing and DNS context. Each offered network has a distinct reachable UDP endpoint. The caller selects the network and service before name resolution. The binding follows the connection through pooling, retries and redirects. A failed route cannot fall back to another network or a direct host connection. Tether does not forward traffic between networks.

One Tether container is the default for networks whose operator accepts shared process access to the keys and a common failure during restart. Deploy separate instances with separate credentials when those risks must be isolated. [WireGuard](https://www.wireguard.com/) · [Userspace network stack](https://pkg.go.dev/golang.zx2c4.com/wireguard/tun/netstack)
