---
title: Peers
description: Nexus view of the LychD instances this one is linked with over A2A. Covers the peer list with connection, link direction and status, how this instance appears as a peer, the peer side panel, searching a peer's Scrolls, enrolling a peer with a Rune, inviting a peer, invitation notifications, availability rules, removing a peer, mockups still needed, and open questions.
icon: material/account-network-outline
---

# :material-account-network-outline: Peers

> _A name is not a key._

!!! summary "Introduction"
    Peers lists the other LychD instances this one is linked with, how each is reached, which way the link works and whether each is available. The Magus enrols a peer with the Rune it sent, invites a peer with a Rune of this instance, inspects the Scrolls a peer offers, and sets when this instance takes work.

!!! note "Design draft"
    No peer API exists yet. Every section below is a proposal for discussion.

## Purpose

The Magus opens Peers to:

- see every peer, how it is reached and whether it is available before a graph depends on it
- answer an invitation, or see one this instance sent
- enrol a peer with its Rune, or invite one with a Rune of this instance
- find a Scroll a peer offers, and ask to send it or be taught it
- set when this instance is available to peers
- remove a peer that should no longer be linked

From Peers, the Magus goes to [Scrolls](scrolls.md) to change what this instance offers, to [Loom](../../loom/index.md) to use a peer in a graph, or to [Orb](../../orb/index.md) to follow a task.

## Peer list

Above the list, a bar shows this instance as a peer: its name, its availability and how many Scrolls it offers, with a link to [how peers see it](scrolls.md#as-peers-see-you).

Each row shows one peer:

| Column | Shows |
| --- | --- |
| Peer | The label the Magus gave the peer, and its ID |
| Connection | **Tether** with the private network and address, or **Direct** with the public address |
| Link | **You to them** when this instance may send Scrolls, **Them to you** when the peer may, or **Both ways** |
| Status | **Offline**, **Online · Busy**, **Online · Ready** or **Emergency only**, which shares resources only for tasks the peer marks as urgent |

Rows with **Invitation pending** stay at the top, whether the peer invited this instance or this instance invited the peer, with the time left before the invitation expires.

!!! note "Mockup needed"
    Peer list with two pending invitations, one received and one sent, and four peers covering each link direction and status. Use the Altar shell with the Nexus menu and no breadcrumb above the title.

## Peer side panel

Selecting a peer opens the A2A tab in the right sidebar, next to the existing tabs:

- **Status and connection**: availability, route, address and key, which the Magus can edit
- **Link**: the Sigils each side holds on the other. When the peer has no access to this instance, **Send them my Rune** makes the link work both ways
- **Scrolls they offer**: the first few, with a link to search all of them
- **About them**: whether they are open to learn Scrolls or locked, and which kinds of Animators they use
- **Their schedule**: hidden unless the peer shares it. The Magus can request it, and the peer decides each time
- **Actions**: change rights, remove the peer

Nothing streams from a peer by default. What a peer is working on stays private to that peer.

!!! note "Mockup needed"
    Side panel open on a peer linked one way, with **Send them my Rune** shown, three of its Scrolls, and a **Request** button for its schedule.

## A peer's Scrolls

A peer may offer many Scrolls, so they open in their own searchable panel. Filters show Scrolls this instance may send, Scrolls that need an Animator this instance lacks, and Scrolls the peer is willing to teach.

Each Scroll shows its input and output types, price, typical time and the Spells it contains, with deterministic Spells marked. From a Scroll, the Magus sends a task or asks to be taught it.

!!! note "Mockup needed"
    The Scroll panel with search, filters and one Scroll expanded to show its Spells, the Animator it needs and the two actions.

## Enrolling a peer

Enrolling connects this instance to a peer, using a Rune the peer's Magus prepared:

1. The Magus opens **Enrol peer**, a dialog over the whole page, and chooses **Through Tether** for a peer on a private network or **Directly** for a peer with a public address, for example behind Caddy.
2. The Magus adds the Rune: a file for Tether, or an address and code for a direct link.
3. The dialog shows what the Rune holds: the peer, its network, its key and the Sigils the peer granted. The Magus may also compare the key with the peer's Magus on another channel.
4. The Magus connects. The peer applies the Sigils at once, or the lowest rights if the Rune carried none.
5. The peer appears with **You to them**, and the side panel opens with what it offers.

Who may enrol a peer follows the `peer:enrol` Sigil. The admin holds every Sigil.

!!! note "Mockup needed"
    The enrol dialog over the peer list, with **Through Tether** chosen, a Rune file added and the rights it grants listed.

## Inviting a peer

Inviting lets another instance connect to this one. The Magus opens **Invite peer**, gives a label, chooses the route, picks the Sigils for the peer and sets how long the Rune stays valid. The defaults are the lowest rights and a single use. The Magus downloads the Rune file, or copies a code for a direct link, and sends it by any channel.

The peer shows as **Invitation pending** until it uses the Rune or the Rune expires.

!!! note "Mockup needed"
    The invite dialog with a Sigil preset, validity of 48 hours, and buttons to download the Rune or copy a code.

## Invitations

When another instance invites this one, a notification appears above the Magus name at the bottom of the Altar menu, and the invitation sits at the top of the peer list. **Review** opens the enrol dialog filled from the peer's Rune. **Decline** removes it.

!!! note "Mockup needed"
    The notification above the Magus name, with the matching **Invitation pending** row at the top of the list.

## Availability

Availability is an option of Peers, opened from the toolbar. The Magus chooses a state by hand, or lets rules decide:

- **Ready** after a set time idle with no Scrolls scheduled, for example one hour
- **Ready** only inside time windows, for example at night and at weekends
- **Emergency only** outside those windows, for tasks a peer marks as urgent
- **Busy** while the Magus is active in Altar

The same dialog sets who may see this instance's schedule: nobody, peers who request it, or peers holding the `schedule:view` Sigil. Peers use the schedule to send work when this instance is idle.

!!! note "Mockup needed"
    The availability dialog with automatic rules switched on and schedule visibility set to on request.

## Removing a peer

Removing a peer ends the link in both directions. Tasks that are not finished end as **Expired** for the sender. Graphs that use the peer show it as missing in Loom.

## Open questions

- Are a peer's rights edited in the side panel or in an Access section of Nexus with Users, Sigils and Privileges?
- Should one person's Sigils stay the same when they use this instance directly, for example from a phone, and through their own instance over A2A?
- Who decides that a task is urgent enough for **Emergency only**, and how is that limited?
- Does Nexus also list instances the same owner runs on other machines, or only peers run by other owners?
