---
title: Users
description: The people who can sign in to a LychD instance, their signed-in devices, and how Nexus adds, suspends, or removes them.
icon: material/account-multiple-outline
---

# :material-account-multiple-outline: Users

> _Every name spoken at the circle answers for itself._

!!! summary "Introduction"
    Users lists the people who can sign in to this instance, the Sigils each one holds, and the devices each one has signed in on. A user with **Manage access** adds people, gives and removes Sigils, ends access at once, and signs out devices. Changes follow [Changing access](index.md#changing-access).

!!! note "Design draft"
    The mockups show the planned view. See [Current API](index.md#current-api) for what exists now.

## Purpose

A user with **Manage access** opens Users to:

- add a person and create a sign-in link
- give or remove a Sigil
- end someone's access, or sign out a lost device
- see who used the instance recently and from which devices

From Users, the reader goes to [Sigils](sigils.md) to see what a Sigil allows, to [Orb](../../orb/index.md) for runs that stopped when access ended, or to the [Overview](../index.md#security-status) for warnings. Opening Users requires **Manage access**. Everyone else sees their own access under **My access** in [Settings](../../settings.md).

## User list

![Users list with six people: Magus as Owner, Ada as Operator, Lin as Viewer, Noor as Member until 31 December, Ivo invited with a sign-in link, and Ravi staged, with a banner counting one staged change](../../../assets/altar/nexus/users-list.png)

From top to bottom, the view shows:

1. **Title** — **Users**, with **Add user** beside it, which opens the form described in [Adding a user](#adding-a-user).
2. **List** — one row per user, with the current user first and the others by name. No section heading repeats the title.

The Nexus sidebar shows when Nexus captured the snapshot, the Codex mode, and a count of staged changes that opens **Review draft**. Where Altar accepts connections appears in the Network row of the [Overview](../index.md#security-status), and for a single owner in [One owner](#one-owner).

| Column | Content |
| --- | --- |
| User | The name, and below it **You** for the current user or the user's note if set. The sign-in name appears in the Inspector. |
| Sigils | **Owner** for an Owner, and each Sigil the user holds, with its end date. |
| Status | The state of the user, described below. |
| Last seen | The last request from any of the user's devices, or the expiry of an unused sign-in link. |

| Status | Meaning |
| --- | --- |
| **Active** | The user can sign in. |
| **Invited** | A sign-in link exists and has not been used. |
| **Staged** | The user is in the locked-mode draft. No sign-in link exists until the host applies the draft, and then the user becomes **Invited**. |
| **Restart required** | Writable mode saved the user, and the deployment applies changes only at restart. [Saving changes](../index.md#saving-changes) |
| **Suspended** | Access ended at once. The Codex still lists the user and the Sigils. |
| **Removed** and **Staged** | Access ended at once, and the removal from the Codex is in the draft. |
| **Out of date** | The host refused the draft because the active Codex changed after it was staged. A reduction stays in force. |

## One owner

![Users with only Magus, marked You and Owner, a note that only Magus can use this instance with Add user and View Sigils, and the Inspector listing two signed-in devices and where Altar can be reached](../../../assets/altar/nexus/users-solo.png)

With only the owner, Users shows one row and **Only you can use this instance**, with **Add user** and **View Sigils**. Selecting the row opens the Inspector described below, with two additions for the current user:

- **Who can reach Altar** — this computer, the Tether peers admitted to Altar, and the local network, each **Open** or **Closed**. Reaching Altar is not access, because every device still signs in.
- **Sign out other devices** — ends every session except the one in use.

The Owner role shows that the last Owner cannot be suspended or removed and that the host can issue a recovery code. [One owner](index.md#one-owner)

## Selected user

![Inspector for Ada showing the Operator Sigil, what Ada can do in each Altar area, two signed-in devices with Sign out, a recent change, and actions](../../../assets/altar/nexus/users-selected.png)

Selecting a row opens the Inspector in the right panel without changing anything. From top to bottom, it shows:

1. **Identity** — the name, the sign-in name, the note, the Rune path, and the status.
2. **Sigils** — the Owner role if given, and each Sigil, when and by whom it was given, and its end date.
3. **Can do** — the combined access by Altar area, in the layout of a Sigil's [Allows](sigils.md#selected-sigil) list. The user sees the same list under **My access**.
4. **Signed in on** — each device by browser and system, how it connects (this computer or a named Tether peer), its last activity, and **Sign out**.
5. **Recent changes** — the latest access changes for this user, who made each, and whether it is **Applied** or **Staged**.
6. **Actions** — **Edit Sigils**, **New sign-in link**, and **Suspend**. The suspend confirmation also offers removal.

The right panel keeps the tabs Altar uses everywhere, so the Bridge conversation stays one click away. Keyboard and narrow-window behavior follow [Paths](../sandbox/paths.md#selected-path).

## Adding a user

![Add a user dialog with the name Ravi, the Member Sigil selected among five Sigils, no end date, and a preview saying the new user is staged until the host applies the draft](../../../assets/altar/nexus/users-add.png)

1. **Add user** opens the dialog.
2. The name is shown in Altar. The sign-in name uses lowercase letters, digits, and single hyphens, is unique on the instance, and names the user's Rune, so it stays fixed. An optional note, such as a team or a role, appears under the name in the list.
3. The Sigils list offers every Sigil with a one-line summary, and **Owner** above them, which only an Owner can choose. The dialog disables a Sigil that the acting user may not give, as described in [Who may give a Sigil](sigils.md#who-may-give-a-sigil).
4. **Until** sets an optional end date for the chosen Sigils. On that date, the access ends without host approval.
5. **After this change** describes what the user will be able to do and whether the new user is staged or saved.
6. **Stage change** in locked mode, or **Save** in writable mode, submits the change.

A user without a Sigil is allowed. The preview then says that the user will see only Settings.

### Sign-in link

Once Vessel loads the new user, **New sign-in link** creates a one-time link. Nexus shows the link once, and the acting user passes it to the person through any private channel. The link works once and for 24 hours, and a new link replaces an unused one. The user shows **Invited** until the link is used. Nexus never sets or shows a password. How the person signs in after opening the link is an [open question](index.md#open-questions).

Any user with **Manage access** can create a link, except that only an Owner can create one for another Owner.

### Refused requests

Nexus disables the save button and explains the refusal next to the field:

| Request | Explanation shown |
| --- | --- |
| Sign-in name already used | Sign-in names are unique. The message links to the existing user. |
| Sigil the acting user may not give | Only a Sigil whose permissions the acting user also holds can be given. |
| **Owner** given by a user without it | Only an Owner can make another Owner. |
| End date in the past | The access would end before it starts. |

## Ending access

![Suspend Noor confirmation listing what takes effect now: two devices signed out, one run stopped and two cancelled, conversations kept, and no host approval needed, with an option to also remove Noor](../../../assets/altar/nexus/users-suspend.png)

**Suspend** opens a confirmation that lists what stops at once: the devices signed out and the runs stopped or cancelled, as described in [Running work when access ends](index.md#running-work-when-access-ends). It also lists what is kept. Suspending needs no host approval, because it only reduces access. **Also remove** stages the removal from the Codex as well, and the access ends at once either way.

![Users after removing Noor, with Noor's row crossed out as Removed and Staged, a banner saying Noor's access ended at 10:46, and the Inspector listing the runs that stopped and the staged removal](../../../assets/altar/nexus/users-removed.png)

After confirmation, the row shows **Suspended**, or **Removed** and **Staged**. The banner says when the access ended, and the Inspector lists the work that stopped with a link to Orb and the staged removal.

- **Restore access** lifts the suspension and discards a staged removal. Any user with **Manage access** can use it, because it never exceeds what the Codex allows.
- **Sign out** on one device ends that device's session only, and the user can sign in again. It suits a lost device when the person should keep access.
- Removing a Sigil from a user with **Edit Sigils** takes effect at once in the same way.
- Every user can sign out their own devices from **My access** in Settings.

Nexus disables **Suspend** and explains why for the last Owner and for the acting user's own account. A user who has lost a device uses **Sign out other devices** instead.

## Other states

| State | What Users shows |
| --- | --- |
| Only the owner | The view in [One owner](#one-owner). |
| Codex writable | Additions show **Restart required**. The sidebar shows **Writable** with a warning that links to the [Overview](../index.md#security-status). |
| Sign-in link expired | The user stays **Invited**, **Last seen** says **Link expired**, and **New sign-in link** creates another. |
| Draft refused | Additions show **Out of date**. Reductions stay in force and show **Out of date** next to **Suspended** or **Removed**. |
| Reactor unreachable | Reactor reports changes, so Users keeps the last known state, shows **Reactor Unreachable** in the sidebar, and cannot confirm that a change took effect. |

## Additions to the earlier mockups

- **Can do** shows the combined access of one user, matching **My access**, instead of a list of separate grants.
- **Signed in on** gives every device its own **Sign out**.
- **Statuses** for staged, invited, suspended, and removed users show what is in force and what waits for the host.
- **One-time sign-in links** keep passwords out of Nexus.
- **Suspend before remove** offers an immediate step that can be reversed.
- **Work that stopped** keeps the consequences of ending access next to the user.

## Open questions

1. **Activity** — Should the Inspector list recent sign-ins with their source, or does that belong in a separate audit view?
2. **Profile** — Can a user change their own display name in Settings, or only a user with **Manage access**?
3. **Link delivery** — Is copying the link enough, or should Vessel send it by email?
4. **Devices** — Should users name their devices, and is there a limit per user?
5. **Groups** — Should a Sigil be given to a group of users, or only to individual users?
6. **Storage** — Each user is a Rune in the Codex, and every change goes through the draft or a write to the Codex. Does this file-based approach scale to many users and frequent changes, or should users move to the database while the Codex keeps only what needs host approval?
