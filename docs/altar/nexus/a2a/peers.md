---
title: Peers
description: Nexus view of the LychD instances this one is linked with over A2A. Covers the peer list with filters for connection, link direction and status, adding a peer with the + menu, the Inspector for a peer with its Scrolls section, Edit scroll, track record, schedule requests, invitations in the right sidebar, availability per peer or user, removing a peer, the enrolment study, mockups still needed, and open questions.
icon: material/account-network-outline
---

# :material-account-network-outline: Peers

> _A name is not a key._

!!! summary "Introduction"
    Peers lists the other LychD instances this one is linked with, how each is reached, which way the link works and whether each is available. Peers is about access: who may reach this instance and what each side may ask of the other. Selecting a peer shows everything about it in the Inspector.

!!! note "Design draft"
    No peer API exists yet. Every section below is a proposal for discussion, revised after the design call of 17 December.

## Purpose

The Magus opens Peers to:

- see every peer, how it is reached and whether it is available before a graph depends on it
- invite a peer with a Rune, or add one from a Rune it sent
- see the rights and Scrolls each side offers the other
- request a peer's schedule, or answer a request for this instance's schedule
- set when this instance is available, by default and for chosen peers or users
- remove a peer that should no longer be linked

From Peers, the Magus goes to [Scrolls](scrolls.md) to change what this instance offers, to [Loom](../../loom/index.md) to use a peer in a graph, or to [Orb](../../orb/index.md) to follow a task.

## Peer list

The page has no title or intro text above the list. The app rail and the Nexus menu already show where the Magus is.

The toolbar holds, from the left:

- **+**: opens a short menu with **Invite a peer** and **Add from a Rune**
- filters for **Connection**, **Link** and **Status**
- **Availability**
- search by name or ID

Each row shows one peer:

| Column | Shows |
| --- | --- |
| Peer | The label the Magus gave the peer, and its ID |
| Connection | **Tether** with the private network and address, or **Direct** with the public address |
| Link | **You to them** when this instance may send Scrolls, **Them to you** when the peer may, or **Both ways** |
| Status | **Offline**, **Online · Busy**, **Online · Ready** or **Emergency only**, which shares resources only for tasks the peer marks as urgent |

The list scrolls, so it holds many peers. Invitations do not appear as rows: they open in the right sidebar.

!!! note "Mockup needed"
    Peer list with ten peers covering each link direction and status, a visible scroll bar, the filters, and the **+** menu open. Use the Altar shell with no menu header and no page title.

## Inspector for a peer

Selecting a peer fills the Inspector in the right sidebar. Its tab icon is a magnifying glass. There is no separate A2A or Scrolls tab.

The Inspector shows:

- **Connection**: route and address, which the Magus can edit
- **Scrolls**: the peer's key, the Sigils each side holds on the other (**You to them**, **Them to you**), the Scrolls this instance offers the peer, and the Scrolls the peer offers this instance, with a search over all of them
- **Availability for this peer**: the default, or a custom rule such as weekends only
- **Track record**: how many tasks the peer delivered on time and how many early warnings it sent, over the last 30 days
- **About them**: whether they are open to learn Scrolls, and **Request…** for their schedule
- **Remove peer**

Scrolls in the Inspector are tight rows, like Loom: each shows its name, a short note, and its Spells as a small chain of nodes, with deterministic Spells dashed. A Scroll this instance offers has **Edit scroll**.

Nothing streams from a peer by default. What a peer is working on stays private to that peer.

!!! note "Mockup needed"
    The Inspector on a peer linked both ways, with two Scrolls offered to it, three Scrolls it offers, a custom availability rule and its track record.

## Edit scroll

**Edit scroll** opens a window for one of this instance's Scrolls. A strip at the top shows the Scroll like a small Loom graph: inputs, each Spell, outputs. Below it, three groups:

| Group | Holds |
| --- | --- |
| What | Inputs, outputs, number of Spells, version |
| Where | Where it runs, the Animators it needs, the paths it reads, who gets the result |
| Management | Offer on or off, who may see it, the Sigil needed to send it, minimum notice, whether it may be taught |

**Open in Loom** opens the Scroll's graph for deeper changes. The same window opens from the [Scrolls](scrolls.md) page.

!!! note "Mockup needed"
    The Edit scroll window for a four-Spell Scroll, with the strip and the three groups.

## Requesting a schedule

A peer's schedule is private. **Request…** under **About them** opens a form in the Inspector:

- **What to see**: free and busy blocks only, how full the queue is without Scroll names, or the full schedule
- **For how long**: for example the next seven days
- **Why**: a short reason the peer reads
- **Restrictions accepted**: access ends after the period, nothing is shared with other peers or users, and a single snapshot or live updates

The peer approves, approves less than asked, or declines. This instance shows only what was approved, until access ends.

!!! note "Mockup needed"
    The request form in the Inspector for a busy peer, with free and busy blocks chosen for seven days.

## Invitations and requests

Invitations and schedule requests open as a pop-up in the right sidebar, from the bell above the Magus name. They do not appear in the peer list or in Bridge.

- **Received invitations** show who invited this instance, the route, the rights offered, the key and the expiry, with **Review** and **Decline**.
- **Schedule requests** show the detail, period and reason asked for, with **Approve**, **Approve less** and **Decline**.
- **Sent invitations** show the expiry, with **Copy code** and **Revoke**.

!!! note "Mockup needed"
    The pop-up with one received invitation, one schedule request and one sent invitation.

## Inviting a peer

**+ › Invite a peer** lets another instance connect to this one. The Magus gives a label, chooses **Through Tether** or **Directly**, picks the Sigils for the peer and sets how long the Rune stays valid. The defaults are the lowest rights and a single use.

The Rune holds a WireGuard key made for this pairing. The Magus downloads the Rune file, or copies a code for a direct link, and sends it by any channel. The invitation stays under **Sent** in the pop-up until it is used or expires.

Who may invite follows the `peer:enrol` Sigil. The admin holds every Sigil.

!!! note "Mockup needed"
    The invite dialog with a Sigil preset, validity of 48 hours, the pairing key, and buttons to download the Rune or copy a code.

## Adding a peer from a Rune

**+ › Add from a Rune** connects this instance to a peer whose Magus sent a Rune. The dialog shows the peer, its network, its WireGuard key and the Sigils it granted before the Magus connects. Without a Sigil preset, rights are the lowest.

!!! warning "Under study"
    How a peer proves who it is, and whether the WireGuard key is its identity also for peers with a public address, is being studied before this flow is designed further.

## Availability

**Availability** sets when this instance takes work:

- a **default** for everyone: a state chosen by hand, or rules such as **Ready** after an hour idle, or only inside time windows
- **custom rules** for chosen peers or users, for example weekends only for one peer, **Emergency only** for another, or always for a user on a phone

A custom rule for one peer can also be set from its Inspector. The same dialog sets who may see the schedule: nobody, on request, or peers holding the `schedule:view` Sigil.

!!! note "Mockup needed"
    The availability dialog with automatic default rules and three custom rules.

## Removing a peer

Removing a peer ends the link in both directions. Tasks that are not finished end as **Expired** for the sender. Graphs that use the peer show it as missing in Loom.

## Not yet

Advanced peer management, such as groups of peers and shared policies, is postponed for six to nine months.

## Open questions

- How does a peer prove who it is? Is the WireGuard key its identity, also for **Direct** peers?
- When a peer's custom availability and the default clash, which wins?
- Which detail levels and restrictions should a schedule request offer?
- Should one person's Sigils and availability stay the same when they use this instance directly, for example from a phone, and through their own instance over A2A?
- Who decides that a task is urgent enough for **Emergency only**, and how is that limited?
- Does Nexus also list instances the same owner runs on other machines, or only peers run by other owners?
