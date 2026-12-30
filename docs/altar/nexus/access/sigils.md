---
title: Sigils
description: The permissions a user can hold, which ones the default Sigils include, and how Nexus creates and edits a Sigil.
icon: material/draw-pen
---

# :material-draw-pen: Sigils

> _On your mark._

!!! summary "Introduction"
    A Sigil is a named set of permissions. Setup creates three default Sigils, **Operator**, **Member**, and **Viewer**, and a user with **Manage access** can edit them or create more. **Owner** is a role, not a Sigil. A **major** permission covers a whole Altar area, such as **Run workflows**. A **minor** permission limits a major one to named items, such as running only the Release review workflow. [Users](users.md) shows who holds which Sigil, and this page defines what each one allows. Changes follow [Changing access](index.md#changing-access).

!!! note "Design draft"
    Altar has this view on a mock API. See [Current API](index.md#current-api) for what exists now. The mockups came first, so the text is right where they differ.

## Purpose

People open Sigils to:

- check what a Sigil allows before giving it
- find which Sigil includes a permission, for example switching Soulstones
- create a narrower Sigil, such as one that runs some workflows but not others, or only approves releases
- remove a permission from everyone who holds a Sigil

From Sigils, the reader goes to [Users](users.md) to give a Sigil or to see who holds it. Any user with **View Nexus** can view Sigils. Changing them requires **Manage access**.

## Sigil list

![Sigils list with the built-in Owner, Operator, Member, and Viewer Sigils and two custom Sigils, Docs editor and the staged Release approver](../../../assets/altar/nexus/sigils-list.png)

From top to bottom, the view shows:

1. **Defaults** — Operator, Member, and Viewer, created at setup.
2. **Custom** — the Sigils created on this instance, with **New Sigil**.

The snapshot time, the Codex mode, and staged changes appear in the Nexus sidebar, as in [Users](users.md#user-list).

| Column | Content |
| --- | --- |
| Sigil | The name and a one-line summary. |
| Permissions | The number of permissions it includes. |
| Held by | The users who hold it, including staged users. |
| Status | **Active**, **Staged**, **Restart required**, or **Out of date**, with the meanings in [Users](users.md#user-list). |

## Permissions

The table lists the major permissions. A minor permission names its items after the major one, such as **Run workflows**: Release review, Update docs. [Minor permissions](#minor-permissions)

| Area | Permission | Allows | Operator | Member | Viewer |
| --- | --- | --- | --- | --- | --- |
| Bridge | **Use Bridge** | Converse and start runs from a conversation. | ✓ | ✓ | — |
| Atlas | **View projects** | Open projects and their history. | ✓ | ✓ | ✓ |
| Atlas | **Create projects** | Create new projects. | — | — | — |
| Atlas | **Edit projects** | Change existing projects. | — | — | — |
| Loom | **View workflows** | Open workflows and their revisions. | ✓ | ✓ | ✓ |
| Loom | **Run workflows** | Start a workflow. A run can request the Soulstone switch its steps need, which waits for active work to finish. | ✓ | ✓ | — |
| Loom | **Create workflows** | Create new workflows. | — | — | — |
| Loom | **Edit workflows** | Change existing workflows. | — | — | — |
| Loom | **Approve steps** | Approve or decline a step that waits for a person. | ✓ | — | — |
| Orb | **View all runs** | See the runs of every user. Without it, a user sees only their own runs. | ✓ | — | ✓ |
| Nexus | **View Nexus** | Open Nexus and view Sigils without changing anything. | ✓ | — | ✓ |
| Nexus | **Edit sandbox** | Change Paths and Execution. | ✓ | — | — |
| Nexus | **Edit Animators** | Add, edit, and remove Soulstones and Portals. | ✓ | — | — |
| Nexus | **Switch Soulstones** | Switch or stop any Soulstone from Nexus after active work finishes. | ✓ | — | — |
| Nexus | **Force switch** | Interrupt active work during a switch. | — | — | — |
| Nexus | **Manage access** | Open Users and change users and Sigils. | — | — | — |
| Nexus | **Edit A2A** | Change peers and what this instance shares with them. | — | — | — |
| Applications | **Use applications** | Open applications such as Scavenger and Atelier. | ✓ | ✓ | — |

An Owner has all 18 major permissions. By default, **Operator** includes 11, **Member** 5, and **Viewer** 4.

### Minor permissions

In a custom Sigil, a minor permission nests under its major one: **View projects** and **Edit projects** can cover only named projects, and **View workflows**, **Run workflows**, **Edit workflows**, and **Approve steps** only named workflows. In Orb, **View all runs** can cover only the runs of named workflows, so a user sees every run of those workflows and no others. **Create projects** and **Create workflows** have no minor permissions, because the item does not exist yet. The creator of a project or workflow can view and edit it. For example, **Release approver** allows **Approve steps** only in the Release review workflow. Every workflow, including the built-in workflows LychD ships, has its own minor permissions, and the Loom Inspector shows their names so that a Sigil can include them. The default Sigils start with only major permissions. Atlas and Loom get minor permissions first, and other areas follow, as [Named items](#open-questions) describes.

### Where Nexus checks them

| View | To view | To change |
| --- | --- | --- |
| [Paths](../sandbox/paths.md) | **View Nexus** | **Edit sandbox** |
| [Execution](../sandbox/execution.md) | **View Nexus** | **Edit sandbox** |
| [Soulstones](../animators/soulstones.md) | **View Nexus** | **Edit Animators** to edit a Rune, **Switch Soulstones** to switch or stop, and **Force switch** for **Interrupt active work** |
| [Portals](../animators/portals.md) | **View Nexus** | **Edit Animators** |
| [Scrolls](../animators/scrolls.md) | **View Nexus** | **Edit A2A** |
| [Users](users.md) | **Manage access** | **Manage access** |
| Sigils | **View Nexus** | **Manage access** |
| [Peers](../a2a/peers.md) | **View Nexus** | **Edit A2A** |

A view hides an action that the user may not take, and Vessel checks the permission again when the request arrives. Hiding a button only spares the user a refusal.

### Owner and default Sigils

**Owner** is a protected role on the user, not a Sigil. An Owner has every Altar permission, including permissions that later releases add, so the role has no permission checklist. The last Owner cannot be suspended, removed, or lose the role, and making a user an Owner follows the [configuration modes](../../../covenants/12-configuration.md#configuration-modes) like any other addition.

Setup creates **Operator**, **Member**, and **Viewer** as Runes in `runes/access/sigils/`. They are edited like custom Sigils, and upgrades keep local edits.

A release never changes an existing Sigil. Its notes name any new permission, and a user with **Manage access** adds it where needed.

## Selected Sigil

![Inspector for the built-in Operator Sigil listing its eleven permissions by area, the permissions it does not include, Ada as its holder, a note on releases, and Copy as custom Sigil](../../../assets/altar/nexus/sigils-selected.png)

Selecting a row opens the Inspector without changing anything. From top to bottom, it shows:

1. **Identity** — the name, the Rune path, and the status.
2. **Allows** — one heading per area with its icon and color, folded by default. An unfolded area shows one permission per line without repeating the area name, and a minor permission lists its items on the lines below it. The section scrolls when the list is long, and dragging its edge makes it taller.
3. **Held by** — each holder, when the Sigil was given, and its end date if set. The list scrolls when many people hold the Sigil.
4. **Actions** — **Edit**, **Copy**, and **Remove**.

The Inspector shows no list of missing permissions. A Sigil only allows, so anything outside **Allows** is denied, and with minor permissions such a list would grow with every workflow and project.

## Creating and editing

![Edit Docs editor dialog adding Approve steps on the Update docs workflow and removing Use applications, with a preview saying the removal takes effect now for Ivo and the addition is staged](../../../assets/altar/nexus/sigils-edit.png)

**Copy** opens the editor with the permissions of an existing Sigil. **New Sigil** opens it empty, and **Start from** fills in the permissions of any Sigil. **Edit** opens the same editor for any Sigil, defaults included.

| Field | Content |
| --- | --- |
| Name | Unique on the instance. It names the Sigil's Rune when created. |
| Summary | An optional line that tells the Sigil apart in lists. |
| Held by | The current holders, read only. Sigils are given in [Users](users.md). |
| Permissions | A checklist by area. Atlas and Loom permissions offer **All** or **Only** with named items. Added and removed permissions are marked. |

**After this change** separates what takes effect now from what waits. A removed permission ends at once for every holder. An added permission, a new Sigil, or a wider scope follows [Saving](index.md#saving). Removing a custom Sigil ends its access at once for every holder and stages the removal of its Rune.

### Who may give a Sigil

Giving a Sigil, editing one, or adding a permission requires **Manage access**. In addition, the acting user must hold every permission the Sigil will include, and only an Owner can make another user an Owner. A user with **Manage access** therefore cannot give anyone, including themselves, more than they already have.

### Refused requests

| Request | Explanation shown |
| --- | --- |
| Name already used | Sigil names are unique. The message links to the existing Sigil. |
| Permission the acting user does not hold | Only permissions the acting user also holds can be added. |
| No permission selected | A Sigil needs at least one permission. |

## Open questions

1. **Granularity** — Are 18 permissions enough? Should each application declare its own permissions instead of sharing **Use applications**? (Answer: granularity comes from minor permissions nested under the major ones, such as viewing or editing only named projects or workflows, rather than from more major permissions. Creating is separate from editing. Whether each application declares its own permissions is still open.)
2. **Named items** — Should other permissions name items, such as one folder in Paths or one Soulstone? (Answer: yes, every area with named items gets minor permissions. Orb follows Loom, because its runs belong to workflows. Which other areas follow, and in what order, is still open.)
3. **A2A** — Which permissions will the A2A views need besides **Edit A2A**?
4. **Release changes** — Should a release that adds a permission to a built-in Sigil ask an Owner first? (Answer: a release no longer changes Sigils. Owners get a new permission at once, and a user with **Manage access** adds it to other Sigils where needed.)
5. **Viewer and Nexus** — Should **Viewer** include **View Nexus**, which shows folder paths and model endpoints?
6. **Exceptions** — Should a major permission allow exceptions, such as running every workflow except one? Today a Sigil only allows, so a user's access is the sum of their Sigils. Exceptions would add deny rules like the nested rules in [Paths](../sandbox/paths.md#open-questions).
7. **Role Sigils** — Should LychD ship default Sigils for its built-in workflows and applications, such as an SDLC runner or an Atelier worker? (Answer: later, once those workflows ship.)
