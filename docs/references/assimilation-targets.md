---
title: Targets
description: Upstream patterns being evaluated for model switching, durable jobs, sandboxing, and the Portal proxy.
icon: material/target
---

Each target records a pattern to investigate, the decision it could inform, and links to any relevant upstream code.

## [llama-swap](https://github.com/mostlygeek/llama-swap) - Model switching

What can Reactor learn from the way llama-swap loads and unloads processes when switching models? [Example configuration](https://github.com/mostlygeek/llama-swap/blob/a109800cc5340e7722895b7baf78b3d16ef19311/config.example.yaml)

## [Pydantic AI Harness](https://github.com/pydantic/pydantic-ai-harness) - Durable agent workflows

Which durability and resume patterns fit LychD's workers and their job boundaries? [Upstream overview](https://github.com/pydantic/pydantic-ai-harness/blob/1297012524c80dc4b67eb3b193691ffe9a0f815a/README.md)

## [nono](https://github.com/nolabs-ai/nono) - Job sandboxing

Which filesystem and network policies can a [Coffin](../sepulcher/coffin.md#backends-to-evaluate) enforce around Vessel or a delegated job? [Upstream overview](https://github.com/nolabs-ai/nono/blob/ab24e1f671924442217aa5c95511be3d1dc7bc7c/README.md)

## [nono-proxy](https://github.com/nolabs-ai/nono/tree/ab24e1f671924442217aa5c95511be3d1dc7bc7c/crates/nono-proxy) - Portal credentials

Evaluate the standalone proxy for Linux and macOS against the [Portal proxy requirements](../covenants/40-proxy.md#requirements). Which route checks and credential injection code can a native Windows proxy reuse in Rust? Verify integration with MXC on Windows. [Route policy](https://github.com/nolabs-ai/nono/blob/ab24e1f671924442217aa5c95511be3d1dc7bc7c/crates/nono-proxy/src/route.rs) · [MXC proxy support](https://learn.microsoft.com/en-us/windows/apps/develop/mxc/policy#use-a-custom-network-proxy)
