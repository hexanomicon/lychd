---
title: Scrolls
description: How Nexus groups existing Loom workflows into named ScrollSets and shares a set with chosen A2A peers. Covers the set list, the Inspector, creating and editing a set, the preview of which peers gain or lose Scrolls, what a peer sees, and removing a set.
icon: material/script-outline
---

# :material-script-outline: Scrolls

> _Offer only what can be kept._

!!! summary "Introduction"
    A Scroll is a whole workflow that produces a result, such as transcribing a meeting. A **ScrollSet** is a named group of Scrolls that the operator can share with chosen [peers](../a2a/peers.md). A set only refers to workflows. [Loom](../../loom/index.md) is where they are made and edited.

!!! note "Design draft"
    No Scroll API exists yet. The mockups show the planned view. The text is right where they differ.

## Purpose

The operator opens Scrolls to:

- group workflows that belong together
- share a set with a peer, or stop sharing it
- check which peers can run a workflow before changing it

From Scrolls, the operator goes to Loom to edit a workflow or to [Peers](../a2a/peers.md) to see everything shared with one peer. Viewing requires **View Nexus**, and changing requires [**Edit A2A**](../a2a/index.md#who-may-change-a2a).

## ScrollSet list

![Scrolls view with four ScrollSets, the Transcripts set selected, and the Inspector listing its three Scrolls and the three peers it is shared with](../../../assets/altar/nexus/scrolls-list.png)

The view has one row per set, sorted by name, and **New ScrollSet** beside the title.

| Column | Content |
| --- | --- |
| ScrollSet | The name and an optional summary. |
| Scrolls | The number of Scrolls in the set. |
| Shared with | The peers that can use the set, or **Nobody**. |
| Status | **Active**, **Staged**, **Restart required**, or **Out of date**, with the meanings in [Users](../access/users.md#user-list). **Missing** marks a set that refers to a workflow that no longer exists. |

## Selected ScrollSet

Selecting a row opens the Inspector without changing anything. From top to bottom, it shows:

1. **Identity** — the name, the Rune path `runes/scrollsets/<name>.toml`, and the status.
2. **Scrolls** — each Scroll with its inputs and outputs, and a link that opens it in Loom.
3. **Shared with** — each peer that can use the set, with a link to the peer.
4. **Actions** — **Edit** and **Remove**.

## Creating and editing

![Edit Transcripts dialog adding the Summarize a meeting Scroll, with a preview saying that Ferro, Juno's lab, and Studio Kade gain it once the host applies the draft](../../../assets/altar/nexus/scrolls-edit.png)

**New ScrollSet** and **Edit** open the same form.

| Field | Content |
| --- | --- |
| Name | Unique on the instance. It names the Rune when the set is created. |
| Summary | An optional line that peers also see. |
| Scrolls | A checklist of the workflows in Loom. Workflows the acting user may not run are disabled. |
| Share with | A checklist of peers. A pending invitation can be chosen too. |

**After this change** names every peer that gains a Scroll and every peer that loses one, before anything is saved. This matters most for a set that is already shared, because one added Scroll reaches all of its peers.

What a peer loses ends at once. What it gains waits for the Codex change, as described in [Saving](../a2a/index.md#saving). A task from a peer that lost its Scroll stops at its next action, and the preview lists those tasks first.

### Refused requests

| Request | Explanation shown |
| --- | --- |
| Name already used | ScrollSet names are unique. The message links to the existing set. |
| No Scroll selected | A ScrollSet needs at least one Scroll. |
| Workflow the acting user may not run | Only Scrolls the acting user may run can be shared. |

## What a peer sees

A peer sees only the sets shared with it: the name and summary of the set, and the name, summary, inputs, and outputs of each Scroll. It never sees the steps, models, or Animators behind a Scroll, the other peers, or that other sets exist.

A peer can hold several sets, and a Scroll can be in more than one. Taking a Scroll out of one set does not end access that another set still gives, and the preview then does not list the peer as losing it.

Sharing a set says what a peer may ask for. Each task still passes [admission](../a2a/index.md#admission).

## Removing a ScrollSet

**Remove** ends the access the set gives at once and stages the removal of its Rune. The confirmation lists the peers that lose Scrolls and the tasks that stop. The workflows themselves stay in Loom.

## Open questions

1. **Revisions** — A change in Loom changes what peers run without any edit here. Should a set follow the newest revision of a workflow, or stay on a chosen one until the operator updates it?
2. **Name** — Is ScrollSet the final name? Shelf, Collection, and Scroll bundle were the alternatives.
3. **Use inside the instance** — Should a Sigil be able to name a ScrollSet instead of listing workflows one by one?
