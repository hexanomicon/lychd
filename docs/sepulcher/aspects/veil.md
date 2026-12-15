---
title: Veil
description: When a deployment needs Caddy and how the public site can stay separate from the private administration interface.
icon: material/shield-key-outline
---

# :material-shield-key-outline: Veil

> _A public door can open onto a single room._

!!! summary "Introduction"
    Veil is the optional Caddy reverse proxy for [approved LychD routes](../../covenants/43-ingress.md). An operator can add HTTPS for a private site or publish selected routes on the internet.

## Example

A studio publishes a static website and an order form. Caddy serves the published files and forwards only `POST /api/orders` to the studio’s handler in Vessel. Vessel checks the request and the caller’s authority. If Vessel stops, Caddy can keep serving the files while the order endpoint returns an error. [Caddy routing examples](https://caddyserver.com/docs/caddyfile/patterns)

The operator reaches Nexus through a separate private connection. Adding a new route to Vessel leaves the public site unchanged. Veil can run on the same host or on a [Gateway](../gateway.md).
