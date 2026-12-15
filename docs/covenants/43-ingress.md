---
title: Ingress
description: How the optional Veil container uses Caddy to publish approved LychD sites and API routes, and who controls the proxy.
icon: material/router-network
---

# :material-router-network: Ingress

> _Only the chosen doors open._

!!! summary "Introduction"
    A business may need a public website and an order API while keeping Altar, Nexus and inference private.

## Requirements

1. **Explicit publication** — the operator chooses which LychD routes to publish. Installing a Composition or joining a VPN must leave publication unchanged.
2. **Independent operation** — local and private access must work without the reverse proxy. Proxy startup and certificate renewal must work while Vessel is stopped.
3. **Limited authority** — each application must enforce its own access rules. The reverse proxy receives only the access needed to serve the approved routes.

## Decision

[Veil](../sepulcher/aspects/veil.md) runs Caddy in its own optional container. For R1, a Composition can declare candidate routes. The operator approves the hostname, exposure, HTTP methods, paths and destination. The deployment writer rejects conflicts and generates the Caddy configuration. Unmatched requests have no route to Vessel. The managed targets are published static assets, Vessel endpoints and explicitly approved services of a Composition.

For R2, the service manager starts Veil independently of Vessel and [Tether](39-vpn.md). Deployment tooling validates each approved configuration before reloading Caddy and keeps the last working revision for restart. If a route is revoked, access must close even if a reload fails. Caddy stores its certificate state in a persistent volume. [Automatic HTTPS](https://caddyserver.com/docs/automatic-https) · [Configuration reload](https://caddyserver.com/docs/api#post-load)

For R3, Vessel checks permissions on its application routes. A separately published service must enforce the permissions its operations require. Veil has no route to PostgreSQL, Soulstones, Reactor or the container engine. Its management interface stays private to the deployment tooling. Provider keys belong to the separate [credential access policy](09-security.md#credential-access).
