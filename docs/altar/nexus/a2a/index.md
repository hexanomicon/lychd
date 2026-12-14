---
title: A2A
description: How Nexus shows the other LychD instances this one works with over A2A. Covers when a request is A2A rather than a model call, what crosses between instances, how a Rune sets up a link with Sigils, the admission checks, the deadline-based task lifecycle, optional x402 payment, and links to the Peers and Scrolls views.
icon: material/handshake-outline
---

# :material-handshake-outline: A2A

> _Know who answers before asking._

!!! summary "Introduction"
    A2A (agent to agent) lets one LychD instance send a Scroll, with a deadline, to another instance run by a different owner, and get the result back. The receiving instance decides whether it can meet the deadline and runs the Scroll on its own hardware, with its own Animators. In Nexus, the Magus sees the peers this instance is linked with, decides which Scrolls it offers or learns, and sets when it is available.

!!! note "Design draft"
    No A2A runtime exists yet, and the [A2A decision](../../../covenants/26-a2a.md) is still empty. These pages describe the planned views, revised after the first review. The [A2A PRD](https://prd.snayu.ai/lychd-nexus-a2a/) shows every screen as a wireframe with numbered requirements.

## Pages

| Question | Page |
| --- | --- |
| Which peers is this instance linked with, in which direction, and are they available? | [Peers](peers.md) |
| How is a peer enrolled or invited? | [Peers](peers.md#enrolling-a-peer) |
| When does this instance take work from peers? | [Peers](peers.md#availability) |
| Which Scrolls does this instance offer, to whom and at what price? | [Scrolls](scrolls.md#offered-scrolls) |
| Will this instance learn Scrolls from peers? | [Scrolls](scrolls.md#learning) |
| What do peers see about this instance? | [Scrolls](scrolls.md#as-peers-see-you) |

## When a request is A2A

| Need | Route |
| --- | --- |
| One model answer, with this instance choosing the provider and model | A [Portal](../../../covenants/40-proxy.md) |
| A finished Scroll from another owner, who chooses how to run it | A2A |

A2A never forwards a provider account, a human subscription or this instance's tools to a peer.

## What crosses between instances

A request carries a Scroll name the peer offers, its inputs and a deadline. The reply is one answer, **Admitted** or **Declined**, and later the result. Models, Animators, tools, private files, Sigils and graph state never cross. A Scroll's Spells cross only when its owner chooses to teach it. A reply is foreign data: it cannot authorize a tool, a payment or another task on this instance.

## Links and rights

A link between two instances starts from a Rune. The Magus of one instance gives the other a Rune holding the address, the keys and, for a peer on a private network, the [Tether](../../../sepulcher/aspects/tether.md) settings. A peer with a public address needs no Tether settings.

A Rune can also carry a Sigil preset. The peer's rights then apply the moment it connects. Without a preset, a new link has the lowest rights.

A link is one way at first: the instance that used the Rune can send Scrolls to the other. The other side sends its own Rune to make the link work both ways.

## Admission

The receiver answers each request once, after these checks:

| Check | Question |
| --- | --- |
| Identity | Is the sender an enrolled peer with its current key? |
| Sigils | Does the sender hold the Sigil for this Scroll? |
| Scroll | Is the Scroll offered and visible to this peer? |
| Deadline | Given the queue and the availability rules, will it finish in time? |
| Animators | Are the Animators its Spells need available? |
| Data and egress | May the inputs be read, and the result returned to this peer? |
| Payment | If the Scroll has a price, is the x402 payment made? |

## Task lifecycle

Nexus and [Orb](../../orb/index.md) show each peer task in one of these states:

`Offered →` **Declined**, or `Admitted → Running →` **Delivered**, **Failed** or **Expired**

The receiver admits a task as **Committed**, meaning it prioritises the task to meet the deadline, or as **Best effort**, meaning the task may still slip. There is no separate acknowledgement and no cancellation. The deadline ends the wait: once it passes, the task is **Expired** and the sender stops waiting.

## Paid Scrolls

x402 is an open way to ask for payment over HTTP. An offered Scroll is free or has a price per task, and payment is part of admission. When sending, the Magus sets a spending limit that this instance never exceeds without asking. The x402 middleware arrives with the A2A runtime.

## Moving on

From A2A, the Magus goes to [Loom](../../loom/index.md) to place a step that may run on a peer, to Orb to follow a peer task, or to [Sigils](../Sigils.md) to see which rights exist.

## Open questions

- After admitting a task as **Committed**, what does a receiver owe if the Magus starts using the instance and the task would slip?
- What exactly does a Rune contain, and how long does it stay valid?
- How are prices, currency and refunds handled for x402 when a task fails or expires?
