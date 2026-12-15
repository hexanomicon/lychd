---
title: Inner
description: LychD terms for services, model connections, configuration, storage, and job isolation.
icon: material/compass-rose
---

# :material-compass-rose: Inner

> _Call each thing by its name._

!!! summary "Introduction"
    LychD names used in configuration files and deployment guides.

| Term | Meaning |
| --- | --- |
| Animator | A handle for a model runtime, either a Soulstone or a Portal. |
| [Codex](../covenants/13-layout.md#user-directories) | The configuration directory containing `lychd.toml` and the Runes. |
| [Coffin](../sepulcher/coffin.md) | A launcher that applies an OS sandbox profile to Vessel or a job and its descendants. |
| Composition | A LychD application that defines its own operations, data and access rules. |
| [Crypt](../covenants/13-layout.md#shared-layout) | The local data directory for workspaces, extensions, and managed database files. |
| [Gateway](../sepulcher/gateway.md) | A separate machine that receives traffic for approved LychD services. |
| [Ghoul](../covenants/14-workers.md) | A worker that consumes background jobs from the PostgreSQL queue. |
| [Portal](../covenants/08-services.md#model-servers) | An Animator backed by an independently managed API on the same host or elsewhere. |
| [Reactor](../sepulcher/reactor.md) | The host service that manages LychD containers and switches conflicting Soulstones. |
| Rune | A TOML configuration file describing a component, such as a Portal or a Soulstone. |
| [Soulstone](../sepulcher/reactor.md#switching-soulstones) | An Animator whose inference container is managed by Reactor. |
| [Tether](../sepulcher/aspects/tether.md) | The optional service that connects approved WireGuard peers to specific LychD services. |
| [Tomb](../sepulcher/tombs.md) | A specialized container for running jobs that need its tools or dependencies. |
| [Updater](../covenants/25-hitl.md#decision) | The protected host tool that applies an operator-approved change to the locked Codex. Release installation uses separate authority. |
| [Veil](../sepulcher/aspects/veil.md) | The optional Caddy reverse proxy that publishes approved LychD routes. |
| [Vessel](../covenants/08-services.md) | The LychD application service. |
