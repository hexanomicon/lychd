---
title: Proxy
description: How Vessel and its jobs use approved API routes while the proxy holds the upstream key.
icon: material/key-chain
---

# :material-key-chain: Proxy

> _Keep the key with its keeper._

!!! summary "Introduction"
    A protected Portal lets Vessel or a job call a provider while the proxy holds the API key.

## Requirements

- **Scoped use** — each caller may use only its approved upstream routes and operations.
- **Proxy-only egress** — when a profile requires it, the execution environment must block direct outbound connections, including those from child processes.

## Decision

The client calls the Portal’s route on the proxy. The proxy authenticates the caller, checks the requested operation against its grant, and adds the key only to requests to the approved provider. This also applies after a redirect. If the proxy or key is unavailable, the call fails without retrying in direct mode. See [Credential access](09-security.md#credential-access) for isolation of the key.

Setting a proxy URL leaves other outbound connections possible. A proxy-only job requires an execution environment or [Coffin](../sepulcher/coffin.md#backends-to-evaluate) that blocks those connections while allowing access to the proxy.

The proxy resolves its credential from the operator’s [configured file](13-layout.md#protected-installation). The [nono credential proxy](../references/index.md#nono-credential-proxy) is the implementation reference.
