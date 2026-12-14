---
title: Peers
description: Nexus view of the LychD instances this one has enrolled. Covers the peer list and connection types, the inspector with a peer's card and recent tasks, enrolling a peer, accepting requests from a peer, refused or untrusted peers, removing a peer, colleague availability, who sees a change, mockups still needed, and open questions.
icon: material/account-network-outline
---

# :material-account-network-outline: Peers

> _A name is not a key._

!!! summary "Introduction"
    Peers lists the other LychD instances this one has enrolled, how each is reached, and what each one advertises. The operator enrolls a peer by confirming its key, inspects its card, chooses whether the peer may also send requests, and removes a peer that should no longer be reachable.

!!! note "Design draft"
    No peer API exists yet. Every section below is a proposal for discussion.

## Purpose

The operator opens Peers to:

- check that a peer is enrolled and reachable before a graph depends on it
- see which public tasks a peer accepts and with what limits
- enroll a new peer after confirming its key with its operator
- let a peer send requests to this instance for a limited time
- see whether a paired colleague is ready to receive a request
- remove a peer whose operator is no longer trusted, or whose key changed

From Peers, the operator goes to [Capabilities](capabilities.md) to allow a peer task in graphs, to [Loom](../../loom/index.md) to use one, or to [Orb](../../orb/index.md) to follow a task.

## Peer list

Each row shows one enrolled peer:

| Column | Shows |
| --- | --- |
| Name | The label the operator gave the peer, with the start of its key fingerprint |
| Connection | **Direct** over HTTPS, or **Tether** with the private network used, and **Reachable**, **Unreachable** or **Unknown** from the last observation |
| Direction | **Calls** when this instance may send tasks, **Receives** when the peer may send tasks here, or both |
| Trust | **Enrolled**, **Pending approval** or **Removed** |
| Tasks | How many public tasks the peer advertises, how many graphs may call, and tasks in progress |
| Colleague | **Ready**, **Busy** or **Unknown** when the two operators have paired |

A peer with a public HTTPS address needs no [Tether](../../../sepulcher/aspects/tether.md) connection. Tether is for peers reached over a private network. This instance may offer its own private network to several peers and also join networks offered by others. Joining a network gives access only to the services admitted on it.

!!! note "Mockup needed"
    Peer list with three peers: one reachable over Tether that calls and receives, one direct peer that is unreachable, one pending approval. Use the Nexus layout of the existing mockups, with the inspector closed.

## Peer inspector

Selecting a row opens the inspector on the right:

- **Identity**: full key fingerprint, who enrolled the peer and when
- **Connection**: the address or Tether network used, and the last observed state with its time
- **Card**: protocol version, public tasks with their input and output types, size limits and coarse availability, each labelled **Advertised**, with the time the card was fetched
- **Recent tasks**: tasks sent to or received from this peer, with their [state](index.md#task-lifecycle) and a link to Orb
- **Colleague**: availability with the time of the last report and when it expires
- **Actions**: refresh the card, allow tasks in [Capabilities](capabilities.md#what-graphs-can-use), accept requests, remove the peer

!!! note "Mockup needed"
    Inspector open on a reachable peer: its card with two public tasks, one running task and one **Lost** task, and a **Ready** colleague report.

## Enrolling a peer

1. The operator enters the peer's address, or chooses a Tether network, and a label.
2. Nexus fetches the peer's public card and shows its key fingerprint.
3. The operator compares the fingerprint with the peer's operator through another channel, such as a call, and confirms it.
4. Nexus saves the enrollment or stages it for host approval, depending on the [configuration mode](../../../covenants/12-configuration.md#configuration-modes). The row shows **Pending approval** until the host applies it.

A key printed inside a card never enrolls itself. Only the operator's confirmation does. Enrolling lets this instance call the peer. It does not let the peer send requests here.

!!! note "Mockup needed"
    The enrollment form at step 3, with the fingerprint shown large and a confirm button that stays disabled until the operator ticks that they compared it.

## Accepting requests from a peer

Receiving is off by default. To accept requests, the operator opens an invitation for one enrolled peer with a time window and the public tasks it may send. When the window closes, new requests are refused and tasks already admitted continue. Each incoming request waits in [Bridge](../../bridge/index.md), where an operator starts it, rejects it or returns a result. The first decision wins.

!!! note "Mockup needed"
    The invitation dialog: peer, allowed tasks, window start and end, and a summary of what the peer will be able to send.

## Refused and untrusted peers

Nexus refuses to enroll, or marks an enrolled peer, when:

- the card's key does not match the enrolled key, which can mean a replaced instance or an impostor
- the card uses a protocol version this instance does not support
- the peer cannot be reached
- a reply arrives that does not match a request this instance sent

Each refusal names the reason and the next step, such as asking the peer's operator for the new fingerprint.

!!! note "Mockup needed"
    An enrolled peer whose key changed: the row in warning colour and the inspector explaining that requests to it are blocked until the operator re-enrolls it.

## Removing a peer

Removing a peer stops new requests to it and from it. Tasks in progress end as **Revoked** on this instance. The peer may still finish its side, and its late reply is not accepted. The row stays as **Removed** until the change applies, then leaves the list. Graphs that call the peer show the missing peer in Loom.

## Colleague availability

Two operators can pair their instances to share a simple availability signal. **Ready** means the other operator welcomes a request. **Busy** means they asked others to hold off. **Unknown** means there is no current report, because the other instance stopped, the report expired, or a copy is delayed.

Each operator starts a time-limited sharing session in Nexus to publish their own state. Stopping the session, letting it expire or restarting ends sharing. Pairing uses its own shared key, separate from peer enrollment. **Ready** is never permission: each task still needs enrollment, an allowed task and admission by the receiver.

!!! note "Mockup needed"
    The colleague panel: this operator's own sharing session with Ready selected and its end time, and one colleague shown as **Unknown** with the time of their last Busy report and its expiry.

## Who sees a change

Every operator of this instance sees enrollments, invitations and removals once they apply. The peer's operator is not notified by this instance.

## Open questions

- Does the first release call tasks on peers, receive tasks from peers, or both? This follows the first open question in [Tether](../../../sepulcher/aspects/tether.md#open-questions).
- How does an operator see and resolve a **Lost** task, and who decides whether to try again?
- Do colleague pairs belong in Peers, or in an Access section with Users and Sigils?
- How often does Nexus refresh a card, and does a changed card need the operator's review?
- Which role may enroll a peer, open an invitation or remove a peer?
- Does Nexus also list instances the same operator owns on other machines, or only peers run by other owners?
