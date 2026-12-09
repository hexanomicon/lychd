---
title: Observability
description: How Orb will relate recorded runs to traces from Vessel and Pydantic AI.
icon: material/telescope
---

# :material-telescope: Observability

> _Follow a run from request to model call._

!!! summary "Introduction"
    [Orb](../altar/orb/index.md) will show a run’s timeline and the activity within a selected attempt.

## Requirements

1. **Local inspection** — recorded run activity must remain available when no external tracing service is connected.
2. **Correlation** — an operator must be able to follow a request from Vessel into its model calls.

## Decision

Orb will read recorded run activity from Oculus (R1). For R2, the server package includes Litestar’s OpenTelemetry integration for HTTP requests and Pydantic AI’s Logfire integration for model calls. The planned integration will use a shared tracer provider with optional export to a local collector. Vessel currently emits structured logs.
