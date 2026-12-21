---
title: Sigils
description: Nexus design for Sigils, the named sets of permissions a user holds. Covers the Sigil list, the sixteen permissions by Altar area and which built-in Sigil includes each, limiting a permission to named workflows or projects, which permissions the Paths, Execution, Soulstones, Portals, Users, and Sigils views check, how built-in Sigils change with releases, the Inspector for a selected Sigil, creating and editing a custom Sigil with immediate removals and staged additions, who may give a Sigil, refused requests, and open questions.
icon: material/draw-pen
---

# :material-draw-pen: Sigils

> _On your mark._

!!! summary "Introduction"
    A Sigil is a named set of permissions. LychD ships four built-in Sigils, and a user with **Manage access** can create custom Sigils from a copy. [Users](users.md) shows who holds which Sigil, and this page defines what each one allows. Changes follow [Changing access](index.md#changing-access).

!!! note "Design draft"
    The mockups show the planned view. See [Current API](index.md#current-api) for what exists now.

## Purpose

People open Sigils to:

- check what a Sigil allows before giving it
- find which Sigil includes a permission, for example switching Soulstones
- create a narrower Sigil for one job, such as approving releases
- remove a permission from everyone who holds a Sigil

From Sigils, the reader goes to [Users](users.md) to give a Sigil or to see who holds it. Any user with **View Nexus** can view Sigils. Changing them requires **Manage access**.

## Sigil list

![Sigils list with the built-in Owner, Operator, Member, and Viewer Sigils and two custom Sigils, Docs editor and the staged Release approver](../../../assets/altar/nexus/sigils-list.png)

From top to bottom, the view shows:

1. **Header** — when Nexus captured the snapshot and the Codex mode.
2. **Built in** — the Sigils that ship with LychD. **Owner** is marked **Fixed**.
3. **Custom** — the Sigils created on this instance, with **New Sigil**.

| Column | Content |
| --- | --- |
| Sigil | The name and a one-line summary. |
| Permissions | The number of permissions it includes. |
| Held by | The users who hold it, including staged users. |
| Status | **Active**, **Staged**, **Restart required**, or **Out of date**, with the meanings in [Users](users.md#user-list). |

## Permissions

| Area | Permission | Allows | Owner | Operator | Member | Viewer |
| --- | --- | --- | --- | --- | --- | --- |
| Bridge | **Use Bridge** | Converse and start runs from a conversation. | ✓ | ✓ | ✓ | — |
| Atlas | **View projects** | Open projects and their history. | ✓ | ✓ | ✓ | ✓ |
| Atlas | **Edit projects** | Create and change projects. | ✓ | — | — | — |
| Loom | **View workflows** | Open workflows and their revisions. | ✓ | ✓ | ✓ | ✓ |
| Loom | **Run workflows** | Start a workflow. A run can request the Soulstone switch its steps need, which waits for active work to finish. | ✓ | ✓ | ✓ | — |
| Loom | **Edit workflows** | Create and change workflows. | ✓ | — | — | — |
| Loom | **Approve steps** | Approve or decline a step that waits for a person. | ✓ | ✓ | — | — |
| Orb | **View all runs** | See the runs of every user. Without it, a user sees only their own runs. | ✓ | ✓ | — | ✓ |
| Nexus | **View Nexus** | Open Nexus and view Sigils without changing anything. | ✓ | ✓ | — | ✓ |
| Nexus | **Edit sandbox** | Change Paths and Execution. | ✓ | ✓ | — | — |
| Nexus | **Edit Animators** | Add, edit, and remove Soulstones and Portals. | ✓ | ✓ | — | — |
| Nexus | **Switch Soulstones** | Switch or stop any Soulstone from Nexus after active work finishes. | ✓ | ✓ | — | — |
| Nexus | **Force switch** | Interrupt active work during a switch. | ✓ | — | — | — |
| Nexus | **Manage access** | Open Users and change users and Sigils. | ✓ | — | — | — |
| Nexus | **Edit A2A** | Change peers and what this instance shares with them. | ✓ | — | — | — |
| Applications | **Use applications** | Open applications such as Scavenger and Atelier. | ✓ | ✓ | ✓ | — |

**Owner** includes all 16 permissions, **Operator** 11, **Member** 5, and **Viewer** 4.

### Named items

In a custom Sigil, an Atlas permission can cover only named projects and a Loom permission only named workflows. For example, **Release approver** allows **Approve steps** only in the Release review workflow. Built-in Sigils always cover whole areas, and every other permission covers its whole area.

### Where Nexus checks them

| View | To view | To change |
| --- | --- | --- |
| [Paths](../sandbox/paths.md) | **View Nexus** | **Edit sandbox** |
| [Execution](../sandbox/execution.md) | **View Nexus** | **Edit sandbox** |
| [Soulstones](../animators/soulstones.md) | **View Nexus** | **Edit Animators** to edit a Rune, **Switch Soulstones** to switch or stop, and **Force switch** for **Interrupt active work** |
| [Portals](../animators/portals.md) | **View Nexus** | **Edit Animators** |
| [Users](users.md) | **Manage access** | **Manage access** |
| Sigils | **View Nexus** | **Manage access** |

A view hides an action that the user may not take, and Vessel checks the permission again when the request arrives. Hiding a button only spares the user a refusal.

### Built-in Sigils

Built-in Sigils ship with LychD rather than as Runes in the Codex, so no Codex edit can change them. **Owner** can never be edited or deleted, and the last user who holds it cannot lose it.

A LychD release can add a permission to a built-in Sigil, for example when a new view needs one. The release passes through [release approval](../../../covenants/25-hitl.md#installing-releases) on the host, and its notes name the change. A custom Sigil keeps exactly the permissions it has, and a new permission reaches it only when someone edits it.

## Selected Sigil

![Inspector for the built-in Operator Sigil listing its eleven permissions by area, the permissions it does not include, Ada as its holder, a note on releases, and Copy as custom Sigil](../../../assets/altar/nexus/sigils-selected.png)

Selecting a row opens the Inspector without changing anything. From top to bottom, it shows:

1. **Identity** — the name, the Rune path or **Ships with LychD**, and the status.
2. **Allows** — the permissions grouped by area, with any named items.
3. **Not included** — the permissions it lacks, so the reader can choose another Sigil or a copy to edit.
4. **Held by** — each holder and when the Sigil was given.
5. **Built in** — for a built-in Sigil, how releases change it.
6. **Actions** — **Copy as custom Sigil**, and for a custom Sigil also **Edit** and **Remove**.

## Creating and editing

![Edit Docs editor dialog adding Approve steps on the Update docs workflow and removing Use applications, with a preview saying the removal takes effect now for Ivo and the addition is staged](../../../assets/altar/nexus/sigils-edit.png)

**New Sigil** and **Copy as custom Sigil** open the editor with a copy of an existing Sigil. **Edit** opens the same editor for a custom Sigil.

| Field | Content |
| --- | --- |
| Name | Unique on the instance. It names the Sigil's Rune when created. |
| Held by | The current holders, read only. Sigils are given in [Users](users.md). |
| Permissions | A checklist by area. Atlas and Loom permissions offer **All** or **Only** with named items. Added and removed permissions are marked. |

**After this change** separates what takes effect now from what waits. A removed permission ends at once for every holder. An added permission, a new Sigil, or a wider scope follows [Saving](index.md#saving). Removing a custom Sigil ends its access at once for every holder and stages the removal of its Rune.

### Who may give a Sigil

Giving a Sigil, editing one, or adding a permission requires **Manage access**. In addition, the acting user must hold every permission the Sigil will include, and only an Owner can give **Owner**. A user with **Manage access** therefore cannot give anyone, including themselves, more than they already have.

### Refused requests

| Request | Explanation shown |
| --- | --- |
| Name already used | Sigil names are unique. The message links to the existing Sigil. |
| Permission the acting user does not hold | Only permissions the acting user also holds can be added. |
| Edit or remove a built-in Sigil | Built-in Sigils ship with LychD. **Copy as custom Sigil** creates an editable copy. |
| No permission selected | A Sigil needs at least one permission. |

## Additions to the earlier mockups

- **Permissions in plain words** replace scope strings such as `altar:read`.
- **One table** answers what each built-in Sigil allows.
- **Not included** shows what a Sigil lacks before it is given.
- **Named items** let a custom Sigil cover one workflow or project.
- **Copies instead of edits** keep built-in Sigils the same on every instance.
- **Where Nexus checks them** lists the permission each Nexus view needs to open and to change.

## Open questions

1. **Granularity** — Are 16 permissions enough? Should each application declare its own permissions instead of sharing **Use applications**?
2. **Named items** — Should other permissions name items, such as one folder in Paths or one Soulstone?
3. **A2A** — Which permissions will the A2A views need besides **Edit A2A**?
4. **Release changes** — Should a release that adds a permission to a built-in Sigil ask an Owner first?
5. **Viewer and Nexus** — Should **Viewer** include **View Nexus**, which shows folder paths and model endpoints?
