---
title: A2A
description: How LychD instances with different owners send each other Scrolls. Covers when a request is A2A rather than a model call, what crosses between instances, the two connection routes and how Vessel authenticates a peer on each, who may change A2A, how the receiver admits a task, and what happens when a reply is lost.
icon: material/handshake-outline
---

# :material-handshake-outline: A2A

> _Know who answers before asking._

!!! summary "Introduction"
    A2A (agent to agent) lets one LychD instance send a Scroll, with a deadline, to an instance run by another owner and get the result back. The receiving instance decides whether to take the task and runs it with its own Animators. [Peers](peers.md) shows the linked instances, and [Scrolls](../animators/scrolls.md) decides what each of them may run.

!!! note "Design draft"
    No A2A runtime exists yet, and the [A2A decision](../../../covenants/26-a2a.md) is still empty. These pages describe the planned views. The [A2A PRD](https://prd.snayu.ai/lychd-nexus-a2a/) lists the numbered requirements.

## When a request is A2A

| Need | Route |
| --- | --- |
| One model answer, with this instance choosing the provider and model | A [Portal](../animators/portals.md) |
| A finished Scroll from another owner, who chooses how to run it | A2A |

A2A never forwards a provider account, a human subscription, or this instance's tools to a peer.

## What crosses between instances

| Crosses | Stays private |
| --- | --- |
| The names of shared [Shelves](../animators/scrolls.md), and each Scroll's name, revision, summary, inputs, and outputs | The steps of a Scroll, its prompts, models, Animators, and tools |
| **Available** or **Unavailable** | The rules behind it, the queue, active tasks, and the schedule |
| One task's inputs, deadline, ETA, progress, and result | Other tasks, files, users, and Sigils |

A result is foreign data. It cannot authorize a tool, a payment, or another task on this instance.

## Connection routes

Each peer uses one route. An instance with a public endpoint can still use Tether.

| | Direct HTTPS | Tether |
| --- | --- | --- |
| How the peer is reached | A public HTTPS address. Caddy is one way to provide it. | A private WireGuard connection through [Tether](../../../sepulcher/aspects/tether.md) |
| What protects the connection | TLS. The certificate proves the address to the caller. | WireGuard. The key identifies the device at the other end. |
| How Vessel authenticates the caller | The peer credential | The peer credential, on a connection from the device Tether admitted for that peer |

The proposal is one **peer credential** for both routes. Each instance issues a long random secret to the other when they first connect. The caller sends it with every request, and the receiver keeps only its hash. The credential stays outside the Codex, like the sign-in credentials of [users](../access/index.md#users-and-sigils), and Nexus never shows it.

Reaching Vessel is never enough. Tether can prove which device is connected but not which service on it is calling, so Vessel checks the credential there too. The instances learn each other's WireGuard public keys from the [Runes they exchange](peers.md#exchanging-tether-keys). This follows the [VPN decision](../../../covenants/39-vpn.md#requirements), which asks the service to authenticate its caller.

## Who may change A2A

A peer is not a [user](../access/index.md#users-and-sigils) and holds no Sigil. What it may run comes only from the Shelves shared with it.

| Action | Permission |
| --- | --- |
| View Peers and Scrolls | **View Nexus** |
| Invite, add, edit, or remove a peer, set availability, and change or share a Shelf | **Edit A2A** |
| Edit the workflow behind a Scroll | **Edit workflows**, in Loom |

A user can share only Scrolls that the user may run. Sharing therefore never gives a peer more than the acting user has, the same rule as for [giving a Sigil](../access/sigils.md#who-may-give-a-sigil).

## Saving

Peers and Shelves are Codex edits that follow [Saving changes](../index.md#saving-changes). As in [Access](../access/index.md#changing-access), a reduction takes effect at once and an addition waits.

| Change | Takes effect |
| --- | --- |
| Remove a peer, stop sharing a Shelf, or take a Scroll off a shared Shelf | At once. The matching Codex edit is staged. |
| Decline a received invitation | At once. It is not in the Codex yet. |
| Add a peer, share a Shelf, or add a Scroll to a shared Shelf | When the Codex change takes effect |

How a change of [availability](peers.md#availability) and a revoked invitation take effect is an [open question](#open-questions).

## Admission

Availability is a hint. The receiver decides only when a real task arrives, using its current policy and capacity, and answers once:

| Check | Question |
| --- | --- |
| Caller | Does the credential belong to a connected peer, on the route set for it? |
| Scroll | Is the requested revision of the Scroll on a Shelf shared with this peer? |
| Availability | Do the rules for this peer allow work now? |
| Inputs | Do the inputs match what the Scroll accepts? |
| Capacity | Can the Animators it needs finish it before the deadline? |

If every answer is yes, the receiver records the task and reserves its capacity in one step, then replies **Admitted** with an ETA. Two tasks can therefore never be promised the same capacity. Otherwise it replies **Declined**. The reply gives no internal reason, because a reason such as a full queue is private.

## Task states

| State | Meaning |
| --- | --- |
| **Sent** | The sender submitted the task and waits for the answer. |
| **Unconfirmed** | No answer arrived, so the peer may or may not have the task. |
| **Declined** | The receiver will not run it. The sender may route the work elsewhere. |
| **Admitted** | The receiver recorded the task, reserved capacity, and gave an ETA. |
| **Running** | The receiver sends progress and a new ETA when it changes. |
| **Delivered** | The result arrived before the deadline. |
| **Failed** | The receiver could not finish the Scroll. |
| **Cancelled** | The sender withdrew the task, or the peer was removed or lost the Scroll. |
| **Expired** | The deadline passed. The sender stops waiting, and the receiver stops the work. |

[Orb](../../orb/index.md) shows the progress and outcome of each task. Nexus shows only totals, in the [delivery history](peers.md#connected-peer) of a peer.

### When the reply is lost

A lost reply must not make two peers do the same work. The sender gives each task an ID before it submits it.

1. When no answer arrives, the task becomes **Unconfirmed**. The sender asks the same peer about that ID.
2. If the peer has the task, it repeats its first answer. Submitting the same ID twice never creates a second task.
3. If the peer has no record, the sender can submit the same ID again.
4. To route the work elsewhere, the sender first cancels the ID with the peer. The peer remembers the cancellation, so a delayed copy of the request is refused.
5. If the peer stays silent, the sender waits until the deadline. After it, neither side may start the task, and the sender can plan the work again.

## Not yet

- **Paid Scrolls** — [x402](https://www.x402.org/), a way to ask for payment over HTTP, could later let a Scroll carry a price. It waits until the runtime exists.
- **Teaching** — copying a Scroll to a peer so that it can run it itself. For now, a peer can only ask the owner to run it.
- **Notifications** — a peer could announce a change of availability. The first release only asks on demand.

## Open questions

1. **Reducing availability** — Should a stricter availability rule, such as **Never** for one peer, take effect at once like other reductions, or wait for the host in locked mode? Waiting would mean that the instance keeps taking work the operator wants to stop.
2. **Revoking an invitation** — Does revoking an unused invitation only cancel its code, or does it also stage the removal of the peer from the Codex?
3. **Protocol** — How do the peer credential, the task ID, and the states map to the [A2A protocol](https://a2a-protocol.org/)? Its public Agent Card should carry only what a stranger may know, never the Shelves. The [A2A decision](../../../covenants/26-a2a.md) should settle this.
4. **Credential rotation** — When does a peer credential expire, and can two instances replace it without a new invitation?
5. **Silent peers** — Is waiting for the deadline acceptable for urgent work, or may the operator accept the risk of doing it twice?
6. **Decline reasons** — Should a peer learn whether a retry could help, for example that the inputs were wrong?
