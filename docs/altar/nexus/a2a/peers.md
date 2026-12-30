---
title: Peers
description: The Nexus view of LychD instances linked over A2A. Covers the peer list with link direction and status, inviting a peer and adding one from a Rune, how invitations follow the Codex mode, the Inspector, shared Shelves in each direction, availability rules, and removing a peer.
icon: material/account-network-outline
---

# :material-account-network-outline: Peers

> _A name is not a key._

!!! summary "Introduction"
    A peer is a LychD instance run by another owner. Peers lists each one with its link direction, its route, and whether it is available. It also holds the invitations that are not finished yet. [Scrolls](../animators/scrolls.md) decides what a peer may run here.

!!! note "Design draft"
    No peer API exists yet. The mockups show the planned view. The text is right where they differ.

## Purpose

The operator opens Peers to:

- see which peers can be used before a workflow depends on one
- invite a peer, or answer an invitation
- check what each side shares with the other
- decide when this instance takes work, and from whom
- end a link at once

From Peers, the operator goes to [Scrolls](../animators/scrolls.md) to change what is shared, to [Loom](../../loom/index.md) to use a peer in a workflow, or to [Orb](../../orb/index.md) to follow a task. Viewing requires **View Nexus**, and changing requires [**Edit A2A**](index.md#who-may-change-a2a).

## Peer list

![Peers list with six rows: Juno's lab linked both ways and Available, Render barn outgoing and Unavailable, Studio Kade incoming and Unknown, Ferro invited, Nadir received, and Orchard staged](../../../assets/altar/nexus/peers-list.png)

From top to bottom, the view shows:

1. **Title** — **Peers**, with **Availability**, **Add from a Rune**, and **Invite a peer** beside it.
2. **List** — one row per peer or pending invitation, sorted by name.

| Column | Content |
| --- | --- |
| Peer | The name the operator gave it, and below it the address or the Tether device. |
| Link | →, ←, or ↔, described below. |
| Route | **Direct HTTPS** or **Tether**. [Connection routes](index.md#connection-routes) |
| Status | The state of the link or of the peer, described below. |
| Checked | When the peer last answered, when an invitation code expires, or **Waiting for reply Rune**. |

The arrow is the only place that shows the direction. Hover or keyboard focus explains it, and screen readers read the explanation.

| Link | Explanation |
| --- | --- |
| → | This instance can send Scrolls to the peer. |
| ← | The peer can send Scrolls to this instance. |
| ↔ | Both can send Scrolls to each other. |
| — | No shared Shelf is known yet. For a received invitation, this instance learns what the peer shares once it connects. |

The direction follows from the shared Shelves, so it is never set by hand.

| Status | Meaning |
| --- | --- |
| **Available** | The peer said that it takes work from this instance now. |
| **Unavailable** | The peer said that it takes no work from this instance now. |
| **Unknown** | There is no fresh answer. |
| **Invited** | This instance invited the peer, and the invitation is not used yet. |
| **Received** | The peer invited this instance, and the link is not finished yet. |
| **Staged** | The peer is in the locked-mode draft. |
| **Restart required** | Writable mode saved the peer, and the deployment applies changes only at restart. |
| **Removed** and **Staged** | The link ended at once, and the removal from the Codex is in the draft. |
| **Out of date** | The host refused the draft because the active Codex changed after it was staged. |

## Connected peer

![Inspector for Juno's lab showing the Tether connection, a fresh Available answer, two Shelves shared with the peer and one shared by it, a custom availability rule, and the delivery history](../../../assets/altar/nexus/peers-selected.png)

Selecting a row opens the Inspector and asks the peer for its availability. From top to bottom, the Inspector shows:

1. **Identity** — the name, the Rune path, and the status.
2. **Connection** — the route, the address, and when the peer was connected.
3. **Their availability** — the last answer and its time, with **Check now**.
4. **Shared with them** — the Shelves this instance shares with the peer. A Shelf unfolds to show its Scrolls and links to [Scrolls](../animators/scrolls.md).
5. **Shared with you** — the Shelves the peer shares with this instance, in the same layout.
6. **Your availability for them** — the default rule, or the rule for this peer.
7. **Delivery history** — the tasks the peer finished for this instance in the last 30 days: **Delivered**, **Expired**, and **Failed**. Orb lists the tasks.
8. **Actions** — **Edit** for the name, the address, and the availability rule, and **Remove**.

Both Shelf lists scroll when they are long. Each instance sees only the Shelves shared with it, and never learns that others exist.

## Inviting a peer

![Invite a peer dialog for Ferro with Direct HTTPS selected, the Transcripts Shelf chosen, and a preview saying what the peer may run and that the invitation is staged](../../../assets/altar/nexus/peers-invite.png)

1. **Invite a peer** opens the dialog.
2. **Name** is the label on this instance. It also names the Rune, `runes/a2a/peers/<name>.toml`.
3. **Route** is **Direct HTTPS** or **Tether**. Direct HTTPS uses the public address of this instance. Tether uses the private address of this instance and needs one more step, described in [Exchanging Tether keys](#exchanging-tether-keys).
4. **Share** lists the Shelves of this instance. None is selected at first, and an invitation without a Shelf is allowed.
5. **After this change** says what the peer will be able to run and whether the change is staged or saved.

An invitation has two parts, and the operator sends both to the peer's owner:

- **The Rune** is a file with this instance's name, route, and address, and on Tether its WireGuard public key. It holds no secret.
- **The invitation code** is a one-time secret. Nexus shows it once. It works once and for 48 hours, and a new code replaces an unused one.

![Inspector for Ferro, an invited peer, showing the approved Shelf, when the code expires, and actions to download the Rune, make a new code, or revoke the invitation](../../../assets/altar/nexus/peers-invited.png)

### Invitations and approval

The code turns on rights that are already approved. It never adds any.

| Codex mode | What happens |
| --- | --- |
| **Locked** (default) | The peer and the Shelves shared with it are **Staged**. Once the host applies the draft, the peer becomes **Invited** and **New code** becomes available, on Tether after the keys are exchanged. |
| **Writable** | The peer is saved and becomes **Invited** once Vessel loads it. |

A Shelf shared later with an invited or connected peer is staged in the same way. The peer cannot use it until the host applies the draft, whether or not the code was already used.

### Exchanging Tether keys

WireGuard connects two devices only when each knows the public key of the other. The two owners therefore exchange Rune files before the first connection:

1. The inviting owner sends the Rune, which holds the public key and address of their Tether.
2. The invited owner adds it and accepts. **Download reply Rune** then gives a file with their own public key and address, which they send back.
3. The inviting owner uses **Add reply Rune** on the invited peer. The new key follows the Codex mode, so in locked mode the host approves it.
4. Once both sides have loaded the keys, **New code** becomes available and the invited owner can connect.

A public key is not a secret, and a private key never leaves its own host. Nexus does not show either key. The reply Rune adds only a way to connect, never a Shelf. Direct HTTPS needs no reply Rune.

## Adding a peer from a Rune

![Inspector for Nadir, a received invitation, showing the route and address, a reminder to check the address with its owner, and Accept and Decline](../../../assets/altar/nexus/peers-received.png)

1. **Add from a Rune** asks for the file the peer's owner sent.
2. The invitation appears in the list as **Received**. Nothing is contacted or saved in the Codex yet.
3. Its Inspector shows the peer's name, route, and address. The operator checks the address with the owner and selects **Accept** or **Decline**.
4. **Accept** saves or stages the peer, depending on the Codex mode.
5. On Tether, the operator sends the [reply Rune](#exchanging-tether-keys) back.
6. Once the peer is active, **Connect** asks for the invitation code. The two instances exchange their [credentials](index.md#connection-routes), and the row shows the availability of the peer.

![Add from a Rune dialog with the file nadir.toml chosen and a summary of the peer it describes](../../../assets/altar/nexus/peers-add.png)

Accepting shares nothing with the peer. The operator shares a Shelf separately when the peer should send work back.

### Refused requests

| Request | Explanation shown |
| --- | --- |
| Name already used | Peer names are unique. The message links to the existing peer. |
| File that is not a peer Rune | The file does not describe an A2A peer. |
| Code used, expired, or revoked | The code no longer works. The peer's owner can make a new one. |
| Reply Rune from another instance | The file does not answer this invitation. |
| Tether keys not exchanged | The peer's owner must add the reply Rune before this route works. |
| Peer does not answer | The peer could not be reached at this address. The code is still unused. |

## Availability

![Availability dialog with a default rule of weekday evenings and two exceptions, Juno's lab always and Studio Kade never](../../../assets/altar/nexus/peers-availability.png)

**Availability** sets when this instance takes work from peers. There is one default rule, and a peer can have its own rule, which replaces the default for that peer.

| Rule | This instance is available |
| --- | --- |
| **Always** | At any time |
| **Never** | At no time |
| **At set times** | On chosen days and between chosen hours, in this instance's time zone |
| **When idle** | After no local work has run for a chosen time |

Each instance evaluates its own rules and reports one word to the peer that asks: **Available** or **Unavailable**. The peer never sees the rule, the queue, active tasks, or a schedule. An answer may differ between peers, because each is asked about itself.

The mockup shows an availability change as staged. Whether a stricter rule should instead take effect at once is an [open question](index.md#open-questions).

### When Nexus asks

A peer is asked only when the answer is needed:

- before a workflow routes work to it
- when the operator selects the peer or uses **Check now**
- after a lost connection returns, if the answer is still needed

Opening the list contacts nobody. An answer counts as fresh for one minute. After that, or when a peer does not answer, the status is **Unknown**. Available is not a promise: the peer decides about each task when it arrives. [Admission](index.md#admission)

## Removing a peer

![Remove Juno's lab confirmation listing what stops now, one task running here cancelled, one task sent there abandoned, and one workflow that needs the peer](../../../assets/altar/nexus/peers-remove.png)

**Remove** ends the link at once in both directions and needs no host approval, because it only reduces access. The confirmation first lists what stops:

- the peer's credential, which this instance no longer accepts
- tasks from the peer, which stop at their next action and end as **Cancelled**
- tasks sent to the peer, which this instance cancels if it can reach the peer, and stops waiting for either way
- Loom workflows that need the peer, which become unavailable

The removal from the Codex is staged in locked mode. The row shows **Removed** and **Staged** until then, and **Discard and restore access** brings the peer back.

**Revoke** withdraws an unused invitation. What it changes in the Codex is an [open question](index.md#open-questions).

## Other states

| State | What Peers shows |
| --- | --- |
| No peers | **No peers yet**, with **Invite a peer** and **Add from a Rune**. |
| Peer removed this instance | The peer refuses the credential. The status is **Unknown**, and the Inspector says **This peer no longer accepts the link**. |
| Invitation code expired | The row stays **Invited**, **Checked** says **Code expired**, and **New code** makes another. |
| Tether not running | Peers on Tether show **Unknown**, and the Inspector says that Tether is not running. |
| Reactor unreachable | Peers keeps the last known Codex state, as in [Users](../access/users.md#other-states). |

## Open questions

1. **Manual check** — Should the owners compare a short fingerprint while pairing? It is left out until there is a concrete step for the operator to follow.
2. **Freshness** — Is one minute right for the availability answer?
3. **Own machines** — Does Peers also list other instances of the same owner, or only those of other owners?
