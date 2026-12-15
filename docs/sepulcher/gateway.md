---
title: Gateway
description: Where Veil can run when a separate machine receives incoming HTTPS traffic.
icon: material/gate
---

# :material-gate: Gateway

> _The gate may stand far from the keep._

!!! summary "Introduction"
    A Gateway is a separate machine that runs [Veil](aspects/veil.md) and forwards approved requests to a LychD service. The same [publication rules](../covenants/43-ingress.md) apply on either host.

For example, a small home server can reach Vessel over a private network. A rented server can use [Tether](aspects/tether.md) to reach a specific application endpoint. The receiving host limits the Gateway to that destination. A Gateway that terminates HTTPS can read the request and response, so the operator must trust it with the contents of each published route.
