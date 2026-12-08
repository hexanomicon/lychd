---
title: HitL
description: What the operator approves before changing Reactor, the active Codex, or code that can read a Portal key.
icon: material/account-supervisor-outline
---

# :material-account-supervisor-outline: HitL

> _Read what you seal._

!!! summary "Introduction"
    Vessel can propose changes to the deployment. Updates to a service that can read a Portal key give new code access to that key.

## Requirements

- **Independent approval** — only the operator can confirm a change, through a channel Vessel cannot control.
- **Exact revision** — approval covers the copy the operator reviewed. An edited proposal requires a new review.

## Decision

When the operator starts ReactorUpdater, it copies the proposal from Vessel’s workspace to a [protected location](13-layout.md#protected-installation) and shows the diff against the active version. On confirmation, it activates that copy as one revision. If another update changed the active version during review, show the new diff and ask again. A declined, interrupted, or incomplete installation leaves the previous revision active.

Before deploying an update to a service that can read a Portal key, the operator approves the specific release, including any dependencies and plugins it loads. This applies to the proxy and to Vessel when it has direct access to the key. Run the approved code from a location that jobs cannot modify.
