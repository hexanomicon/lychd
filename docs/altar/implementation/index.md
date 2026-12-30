---
title: Implementation
description: The plans for building Altar views, one page per phase. Each covers scope, decisions, checkpoints, tests, and what is left for later.
icon: material/hammer-wrench
---

# :material-hammer-wrench: Implementation

> _Lay one stone, then test it._

!!! summary "Introduction"
    Altar is built one view at a time on a mock API. Each phase has a plan here that records its scope, the decisions behind it, and the checkpoints that split the work. The design pages describe what a view does, and [Frontend](../../covenants/15-frontend.md) describes how the code is organized.

| Phase | Scope | State |
| --- | --- | --- |
| [Paths](paths.md) | The shared layout and **Nexus › Paths** | Built on the mock API |
| [Access](access.md) | **Nexus › Users** and **Nexus › Sigils** | Built on the mock API |
| [Paths API](paths-api.md) | **Nexus › Paths** connected to Vessel | Step 1 built: Altar shows real data and cannot save yet |

[Issue #11](https://github.com/hexanomicon/lychd/issues/11) covers the other Nexus views and personal Settings. They have no plan yet.
