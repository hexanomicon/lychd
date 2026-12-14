---
title: Capabilities
description: Nexus view of what this instance publishes to peers and which peer tasks its graphs may call. Covers the published card and its preview, mapping a public task to a local workflow, handling requests that need something this instance lacks, allowing a peer task in graphs, what saving does, mockups still needed, and open questions, including the clash with the Operations capabilities view.
icon: material/swap-horizontal-circle-outline
---

# :material-swap-horizontal-circle-outline: Capabilities

> _Offer only what can be kept._

!!! summary "Introduction"
    Capabilities has two halves. The first decides what this instance publishes to [peers](peers.md): the tasks it accepts, the topics it answers and the material it shares. The second decides which tasks advertised by peers its graphs may call.

!!! note "Design draft"
    No A2A API exists yet. Every section below is a proposal for discussion.

## Purpose

The operator opens Capabilities to:

- publish a task this instance is ready to accept from peers, or withdraw one
- check exactly what peers can see before publishing
- decide what happens when a request needs something this instance does not have
- allow a peer's task in graphs, so it can be placed in [Loom](../../loom/index.md)

## What this instance shares

A list of what peers can see in this instance's card:

| Item | Shows |
| --- | --- |
| Public tasks | Each task with its input and output types and size limits, switched on or off |
| Expertise | Topics on which this instance accepts questions |
| Shared material | Summaries, lessons or topic indexes the operator chose to publish |
| Availability | The coarse availability peers see |

Each public task points to the local workflow that carries it out, with a **View in Loom** link. Only the operator sees that link. Peers see the public task name and types, never the workflow, models or tools behind it.

**Preview** shows the card exactly as a peer receives it. The card follows the A2A Agent Card format, served at `/.well-known/agent-card.json`. It never lists models, tools, private files, Sigils, users or graph state, and the preview makes that visible by showing only what is published.

!!! note "Mockup needed"
    The shared list with two public tasks, one switched off, the inspector showing a task's local workflow link, and the preview panel open beside it.

## When a request needs something missing

A peer may request a task that needs a skill or step this instance does not have. For each public task, the operator chooses one response:

| Choice | Result |
| --- | --- |
| Refuse | Reply that the task cannot be done, naming only the public requirement |
| Ask to be taught | Ask the peer for a bounded teaching bundle, held aside for review. The original request still ends as refused, and a lesson that passes review allows only a new request. |
| Accept a known match | Continue only when this instance already has an exact matching implementation |

The requesting peer can ask to teach but cannot choose the response.

## What graphs can use

A list of tasks advertised by enrolled peers. For each task: the peer, the task name, its input and output types, its limits, and whether graphs may call it. Allowing a task makes it available as a step in Loom. Each call still needs this instance's approval at run time and the peer's admission. While a graph waits for a peer, it releases its local resources and resumes when the result arrives.

!!! note "Mockup needed"
    The graph list with tasks from two peers, one allowed and one not, and the inspector showing a task's input and output types and the graphs that use it.

## Saving

Each change is saved or staged for host approval, depending on the [configuration mode](../../../covenants/12-configuration.md#configuration-modes). A published task reaches peers the next time they fetch the card. An allowed peer task appears in Loom after the change applies.

## Open questions

- The Nexus Operations mockup already uses **Capabilities** for model readiness. Which view keeps the name? One option is **Offers** for this page.
- Who may publish a task: any operator, or only a role granted through a Sigil?
- Should publishing a task always pass host approval, even when the Codex is writable?
- Are shared material and teaching part of the first release, or do they wait for [Memory](../../../covenants/27-memory.md) and later work?
- Should allowing a peer task be per graph, or once for all graphs?
- Paid tasks were planned in the previous project. Does Capabilities need prices now, or later with [x402](../../../covenants/41-x402.md)?
- The previous project named these ideas Scroll, Spell, Intercom, Legion and Necropolis. Which names return, and in which Lexicon entries?
