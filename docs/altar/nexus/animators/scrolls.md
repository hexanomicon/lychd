---
title: Scrolls
description: How Nexus groups existing Loom workflows into named Shelves and shares a Shelf with chosen A2A peers. Covers the list, the Inspector, creating and editing a Shelf, the preview of which peers gain or lose Scrolls, what a peer sees, and removing a Shelf.
icon: material/script-outline
---

# :material-script-outline: Scrolls

> _Offer only what can be kept._

!!! summary "Introduction"
    A Scroll is a whole workflow that produces a result, such as transcribing a meeting. A **Shelf** is a named group of Scrolls that the operator can share with chosen [peers](../a2a/peers.md). A Shelf only refers to workflows. [Loom](../../loom/index.md) is where they are made and edited.

!!! note "Design draft"
    No Scroll API exists yet. The mockups show the planned view. The text is right where they differ.

## Purpose

The operator opens Scrolls to:

- group workflows that belong together
- share a Shelf with a peer, or stop sharing it
- check which peers can run a workflow before changing it

From Scrolls, the operator goes to Loom to edit a workflow or to [Peers](../a2a/peers.md) to see everything shared with one peer. Viewing requires **View Nexus**, and changing requires [**Edit A2A**](../a2a/index.md#who-may-change-a2a).

## Shelf list

![Scrolls view with four Shelves, the Transcripts Shelf selected, and the Inspector listing its three Scrolls and the three peers it is shared with](../../../assets/altar/nexus/scrolls-list.png)

The view has one row per Shelf, sorted by name, and **New Shelf** beside the title.

| Column | Content |
| --- | --- |
| Shelf | The name and an optional summary. |
| Scrolls | The number of Scrolls in the Shelf. |
| Shared with | The peers that can use the Shelf, or **Nobody**. |
| Status | **Active**, **Staged**, **Restart required**, or **Out of date**, with the meanings in [Users](../access/users.md#user-list). **Missing** marks a Shelf that refers to a workflow that no longer exists. |

## Selected Shelf

Selecting a row opens the Inspector without changing anything. From top to bottom, it shows:

1. **Identity** — the name, the Rune path `runes/shelves/<name>.toml`, and the status.
2. **Scrolls** — each Scroll with its [revision](#revisions), its inputs and outputs, and a link that opens it in Loom.
3. **Shared with** — each peer that can use the Shelf, with a link to the peer.
4. **Actions** — **Edit** and **Remove**.

## Creating and editing

![Edit Transcripts dialog adding the Summarize a meeting Scroll, with a preview saying that Ferro, Juno's lab, and Studio Kade gain it once the host applies the draft](../../../assets/altar/nexus/scrolls-edit.png)

**New Shelf** and **Edit** open the same form.

| Field | Content |
| --- | --- |
| Name | Unique on the instance. It names the Rune when the Shelf is created. |
| Summary | An optional line that peers also see. |
| Scrolls | A checklist of the workflows in Loom. Workflows the acting user may not run are disabled. |
| Share with | A checklist of peers. A pending invitation can be chosen too. |

**After this change** names every peer that gains a Scroll and every peer that loses one, before anything is saved. This matters most for a Shelf that is already shared, because one added Scroll reaches all of its peers.

What a peer loses ends at once. What it gains waits for the Codex change, as described in [Saving](../a2a/index.md#saving). A task from a peer that lost its Scroll stops at its next action, and the preview lists those tasks first.

### Refused requests

| Request | Explanation shown |
| --- | --- |
| Name already used | Shelf names are unique. The message links to the existing Shelf. |
| No Scroll selected | A Shelf needs at least one Scroll. |
| Workflow the acting user may not run | Only Scrolls the acting user may run can be shared. |

## Revisions

A Shelf keeps the revision of each Scroll that the operator chose. A change in Loom never reaches peers by itself, because a peer can be offline and would not know that the Scroll changed.

When Loom has a newer revision, the Inspector says **Newer revision in Loom**. **Edit** can then move the Shelf to it. This follows [Saving](../a2a/index.md#saving) like adding a Scroll, and the preview names the peers it reaches.

A peer reads the Shelves shared with it when it connects and before it sends a task. A task names the revision it expects. If the Shelf no longer offers that revision, the receiver declines the task, so a peer that was offline never gets a different Scroll than it asked for.

## What a peer sees

A peer sees only the Shelves shared with it: the name and summary of the Shelf, and the name, revision, summary, inputs, and outputs of each Scroll. It never sees the steps, models, or Animators behind a Scroll, the other peers, or that other Shelves exist.

A peer can hold several Shelves, and a Scroll can be in more than one. Taking a Scroll out of one Shelf does not end access that another Shelf still gives, and the preview then does not list the peer as losing it.

Sharing a Shelf says what a peer may ask for. Each task still passes [admission](../a2a/index.md#admission).

## Removing a Shelf

**Remove** ends the access the Shelf gives at once and stages the removal of its Rune. The confirmation lists the peers that lose Scrolls and the tasks that stop. The workflows themselves stay in Loom.

## Open question

Should a Sigil be able to name a Shelf instead of listing workflows one by one?
