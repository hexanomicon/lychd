---
title: A2A
description: How Nexus shows the other LychD instances this one works with. Covers when a request is A2A rather than a model call, what crosses between instances, the checks every request passes, the peer task lifecycle, and links to the Peers and Capabilities views.
icon: material/handshake-outline
---

# :material-handshake-outline: A2A

> _Know who answers before asking._

!!! summary "Introduction"
    A2A (agent to agent) lets one LychD instance ask another, run by a different owner, to carry out a bounded task. The receiving instance decides whether and how to do the work on its own hardware, with its own models and tools. In Nexus, the operator sees which peers this instance knows, decides what it publishes to them, and chooses which peer tasks graphs may call.

!!! note "Design draft"
    No A2A runtime exists yet, and the [A2A decision](../../../covenants/26-a2a.md) is still empty. These pages describe the planned views. The design draws on the A2A, VPN and Nexus documents of the [previous LychD project](https://github.com/hexanomicon/lychd-old/blob/main/docs/adr/26-a2a.md) and records open questions.

## Pages

| Question | Page |
| --- | --- |
| Which peers can this instance reach, and what does each one offer? | [Peers](peers.md) |
| Is a paired operator ready to receive a request? | [Peers](peers.md#colleague-availability) |
| What does this instance publish to peers? | [Capabilities](capabilities.md#what-this-instance-shares) |
| Which peer tasks may a graph call? | [Capabilities](capabilities.md#what-graphs-can-use) |

## When a request is A2A

| Need | Route |
| --- | --- |
| One model answer, with this instance choosing the provider and model | A [Portal](../../../covenants/40-proxy.md) |
| A finished task from another owner, who chooses how to do it | A2A |

A2A never forwards a provider account, a human subscription or this instance's tools to a peer.

## What crosses between instances

A request carries a task name from the peer's public list and bounded input. The reply carries typed results or an explicit refusal. Models, tools, private files, Sigils, grants, workflow definitions and graph state never cross. A reply is foreign data: it cannot authorize a tool, a payment or another task on this instance.

A peer's card is a claim. It shows what the peer says it accepts, not that the peer is available, trusted or allowed to receive a given request. Nexus labels card details as **Advertised** and keeps them apart from what this instance has verified.

## Checks on every request

A request runs only when each check passes, and each is rechecked when the task resumes or returns a result:

| Check | Question |
| --- | --- |
| Identity | Is the peer enrolled, with a current key that has not been revoked? |
| Task | Is this task, with this kind of content, allowed for this peer? |
| Resources | Does this instance have capacity before the deadline? |
| Tools | Is the task limited to its own exact tool set? |
| Data | May each file or result be read, kept and returned? |
| Egress | May this result leave the instance, to this peer, now? |

## Task lifecycle

Nexus and [Orb](../../orb/index.md) show each peer task in one of these states:

`Received → Admitted → Queued → Running →` **Succeeded**, **Refused**, **Failed**, **Expired**, **Revoked**, **Cancelled** or **Lost**

**Lost** means the outcome on the peer is unknown, for example after a send whose reply never arrived. LychD never resends such a request automatically, because the peer may already be doing the work.

## Moving on

From A2A, the operator goes to [Loom](../../loom/index.md) to place a peer task in a graph, to Orb to follow a run that called a peer, to [Bridge](../../bridge/index.md) to review an incoming request, or to [Sigils](../Sigils.md) to see who on this instance may change A2A settings.
