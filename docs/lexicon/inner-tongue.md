---
title: Inner
description: LychD terms for services, model connections, configuration, storage, job isolation, and A2A work between instances.
icon: material/compass-rose
---

# :material-compass-rose: Inner

> _Call each thing by its name._

!!! summary "Introduction"
    LychD names used in configuration files and deployment guides.

| Term | Meaning |
| --- | --- |
| [Altar](../covenants/15-frontend.md) | The web client through which people use an instance. |
| Animator | A handle for running a model locally or calling a remote provider. |
| Capability | An option an Animator offers a graph, such as a tool-call set or a provider model. |
| [Codex](../covenants/13-layout.md#user-directories) | The configuration directory containing `lychd.toml` and the Runes. |
| [Coffin](../sepulcher/coffin.md) | A launcher that applies an OS sandbox profile to Vessel or a job and its descendants. |
| [Crypt](../covenants/13-layout.md#shared-layout) | The local data directory for workspaces, extensions, and managed database files. |
| Magus | The person operating a LychD instance. |
| [Portal](../covenants/40-proxy.md) | An Animator backed by a remote provider. |
| [Reactor](../sepulcher/reactor.md) | The host service that manages Vessel and switches local model runtimes. |
| [Updater](../covenants/25-hitl.md#decision) | The protected host tool that applies an operator-approved change to the locked Codex. Release installation uses separate authority. |
| Rune | A TOML configuration file describing a component, such as a Portal, a Soulstone, or an A2A peer. |
| [Scroll](../altar/nexus/animators/scrolls.md) | A whole workflow that produces a result. One instance can ask another to run it over A2A. |
| [ScrollSet](../altar/nexus/animators/scrolls.md) | A named group of Scrolls that an operator can share with chosen A2A peers. |
| [Sigil](../altar/nexus/access/sigils.md) | A named set of permissions that a user of an instance holds. A user may do whatever any of their Sigils allows. |
| [Soulstone](../sepulcher/reactor.md#switching-soulstones) | An Animator with a locally managed runtime. |
| Spell | One step of a Scroll, either agent work or a deterministic transformation. |
| [Tether](../sepulcher/aspects/tether.md) | The native helper that connects approved WireGuard peers to LychD services. |
| [Tomb](../sepulcher/tombs.md) | A specialized container for running jobs that need its tools or dependencies. |
| [Vessel](../covenants/08-services.md) | The LychD application service. |
