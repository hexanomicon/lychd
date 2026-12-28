---
title: Access
description: Who can use a LychD instance and what each person may do, how access is added through the Codex or reduced at once, and what happens to running work when access ends.
icon: material/account-key-outline
---

# :material-account-key-outline: Access

> _Ask and it shall be given to you._

!!! summary "Introduction"
    Access decides who can use this instance and what each person may do, through [Users](users.md) and [Sigils](sigils.md). Changes go through the Codex, but any reduction of access takes effect at once.

!!! note "Design draft"
    Altar has these views on a mock API, but LychD has no user accounts yet. [Current API](#current-api) covers what protects Nexus now, and [Planned API](#planned-api) what the views need. The mockups came first, so the text is right where they differ.

## Purpose

People open Access to:

- see who can sign in, on which devices, and from where Altar can be reached
- add a person and choose what that person may do
- end someone's access at once, or sign out a lost device
- check what a Sigil allows before giving it
- find out why a request was refused

Access opens from the Nexus sidebar. From a user, the reader goes to that user's Sigils, and from a Sigil, to the users who hold it. Each user sees their own access under **My access** in [Settings](../../settings.md). [Orb](../../orb/index.md) shows the runs that stopped when access ended. [Paths](../sandbox/paths.md) and the [Animators](../animators/index.md) views check the permissions that [Sigils](sigils.md#where-nexus-checks-them) lists.

## Users and Sigils

| | User | Sigil |
| --- | --- | --- |
| What it is | A person who can sign in | A named set of permissions |
| Where it is kept | One Rune per user in `runes/access/users/` | One Rune per Sigil in `runes/access/sigils/`, including the defaults setup creates. [Shared layout](../../../covenants/13-layout.md#shared-layout) |
| What it holds | A name, a sign-in name, an optional note, the Owner role if given, and Sigils, each with an optional end date | Permissions, each on a whole Altar area or on named items |
| Kept outside the Codex | Sign-in credentials and signed-in devices | Nothing |

- Access is denied by default. A user's access is the sum of that user's Sigils. An Owner has every permission. A Sigil only allows. Nothing in a Sigil forbids, and suspension is the only way to block a user who holds Sigils.
- A user without a Sigil can sign in and see only Settings.
- A Sigil that nobody holds allows nothing.
- An A2A peer, a Tether device, and a LychD service are not users. A device admitted through [Tether](../../../sepulcher/aspects/tether.md) can reach Altar, and the person using it still signs in.

**Owner** is a role, not a Sigil, for the person who installed LychD and anyone trusted equally. Setup also creates three default Sigils, which can be edited: **Operator** for running the instance, **Member** for using it, and **Viewer** for looking without changing anything. [Owner and default Sigils](sigils.md#owner-and-default-sigils)

## One owner

Installation creates the first user and makes that user an Owner. Most instances start with this one person, so Access must be useful before anyone else joins. For a single owner, Access is a security check rather than a list of people: it shows which devices are signed in, where Altar can be reached, and what sharing would allow. [Users](users.md#one-owner) shows this view.

The last user with **Owner** cannot be suspended, removed, or lose the role. An invited Owner does not count until the first sign-in, because the sign-in link may expire unused. If the owner is locked out, an authorized operator runs `lychd recovery` on the host. The command prints a short-lived, single-use code and keeps only its hash, expiry, and target Owner in protected host storage. The owner enters the code in Altar, Vessel forwards it to the host for verification, and the host invalidates it once redeemed. Vessel cannot issue or verify a code on its own.

## Changing access

The Codex sets the most access anyone can have, and Nexus can reduce it at once.

| Change | Takes effect |
| --- | --- |
| Sign out a device | At once |
| Suspend a user | At once. It ends the user's sessions and refuses sign-in. |
| Remove a Sigil from a user, or a permission from a Sigil | At once. The matching Codex edit is staged to make the change permanent. |
| Remove a user | At once, as a suspension. The removal from the Codex is staged. |
| Lift a suspension with **Restore access** | At once, up to what the Codex allows |
| End date of a Sigil reached | At once, without any action |
| Add a user, give a Sigil, or add a permission | When the Codex change takes effect, as described in [Saving](#saving) |

A reduction cannot raise anyone's access, so it needs no host approval even if code running in Vessel is compromised. An addition is how a compromised Vessel could grant itself power, so additions follow the [configuration modes](../../../covenants/12-configuration.md#configuration-modes) and need [human approval](../../../covenants/09-security.md#requirements) in the default locked mode.

Vessel keeps each immediate reduction in memory, with no database. In the same save it stages the Codex edit in locked mode or writes it in writable mode. After a restart, Vessel reapplies the reductions found in the draft, so a reduction stays in force until the host applies or discards the draft, or someone with **Manage access** lifts it. Lifting is safe for the same reason as reducing: it never exceeds what the Codex allows. Discarding a staged reduction lifts it as well, so its button reads **Discard and restore access**. One save can do both. [Editing a custom Sigil](sigils.md#creating-and-editing) removes one permission at once and stages an added one.

## Saving

Additions follow [Saving changes](../index.md#saving-changes). Reductions are the one exception: they take effect at once, as described above, and the row shows **Suspended**, or **Removed** with **Staged**, until the host applies the draft.

Nexus checks a form as it is filled in, and Vessel checks the request again when it saves, including whether the acting user may give what the change adds.

Vessel applies access changes one at a time. If two users with **Manage access** suspend or remove each other at the same moment, the first change applies and Vessel refuses the second, because its sender no longer has access. The last Owner can never be suspended or removed, so this race cannot leave the instance without an Owner.

### Who sees a change

| Who | After an addition | After a reduction |
| --- | --- | --- |
| The user who acted | Immediately, as **Staged** or **Restart required** | Immediately, as **Suspended**, **Removed**, or a shorter **Can do** list |
| Other users with **Manage access** | Immediately, through a live event from Vessel. All of them share one draft per deployment. | Immediately, through a live event from Vessel |
| The affected user | Once Vessel reloads the applied Codex. New areas appear at once, through a live event from Vessel. | At the next request. A signed-out device returns to sign-in, and open pages hide what is no longer allowed. |
| Vessel | When it reloads the applied Codex, or at its next start in restart-only mode | At once |
| Running work | At the run's next action, which checks current access. A workflow step that Loom marked unavailable stays unavailable for the rest of the run. | As described in [Running work when access ends](#running-work-when-access-ends) |

## Running work when access ends

A run acts for the user who started it. Before each action, such as a tool call, a file write, or a request to switch a Soulstone, Vessel checks that user's current access. A run never keeps the access its user had when it started.

| Run state | When its user is suspended or removed |
| --- | --- |
| Queued | Cancelled |
| Running | Stops at its next action. A model reply in progress may finish, but Vessel carries out none of the actions it requests. |
| Waiting for a person to approve a step | Cancelled |
| Waiting for a Soulstone switch | Cancelled |

[Orb](../../orb/index.md) shows each of these runs as **Stopped · Access removed**, with who ended the access and when. Nothing restarts when access returns, so the user starts the work again.

When a user loses only some access, a run continues while the remaining Sigils allow each action. The first refused action stops the run and names the missing permission. The user's conversations and results are kept.

Before a reduction takes effect, the confirmation lists the runs it will stop and the Loom workflows that need the removed access, and asks the acting user to confirm, as in [Paths](../sandbox/paths.md#changing-or-withdrawing-access). Loom then marks those workflows as unavailable for that user. Most workflows need no particular Sigil, so this is rare. A workflow that depends on an A2A peer stops working when the peer is removed, which is not a Sigil change.

## Security status

Access adds only warnings to the [security status](../index.md#security-status). Counts of users and Sigils stay in Users and Sigils.

| Area | Warning |
| --- | --- |
| Network | Where Altar accepts connections: this computer, Tether peers, or the local network. A warning when Altar accepts connections from the local network. [Network access](../../../covenants/09-security.md#network-access) |
| Configuration | A notice for each reduction that is in force but not yet in the Codex, because the Codex and the active access differ until the host applies the draft. |

A dot beside Users in the sidebar marks a staged reduction or an expired sign-in link. A Sigil that lost a permission puts the dot beside Sigils until the host applies the draft.

## Open questions

1. **Sigil meaning** — Earlier designs used Sigil for the authority record attached to one request. These pages use it for the named set of permissions a user holds. The meaning needs confirmation, and the [Lexicon](../../../lexicon/inner-tongue.md) and [Ward](../../../sepulcher/aspects/ward.md) must match it.
2. **Sign-in** — Should users sign in with passkeys, passwords, or both? How does the first Owner sign in after installation? (Answer: passwords only for now. The first Owner's sign-in is still open.)
3. **Content** — Can an Owner read other users' conversations and results, or only manage their access? (Answer: the host operator can always read them from the database, so Access cannot hide them. Whether Altar shows them to an Owner is deferred.)
4. **Removed users' content** — When a user is removed, are that user's conversations and results kept, handed to another user, or deleted? (Answer: kept. Removal deactivates the user, and the content stays with that user. It can be archived or deleted later.)
5. **Recovery** — Which host command issues a new Owner sign-in link, and what must the host operator prove to use it? (Answer: `lychd recovery` prints a single-use code, as described in [One owner](#one-owner). Which host accounts may run it is still open.)
6. **Remote owners** — In locked mode, adding a user needs someone at the host. Should the [future browser approval](../../../covenants/25-hitl.md#future-browser-approval) cover access changes? (Answer: no. In locked mode, access changes are approved only through the host CLI, because browser approval would add a privileged web surface. Remote access management works only in writable mode for now. Browser approval for access would need its own security design in which the host verifies the exact change.)
7. **Reload** — Additions reach Vessel at its next start. Should Vessel reload access while running, as [Paths](../sandbox/paths.md#open-questions) also asks? (Answer: yes, by default. To shrink the attack surface, the operator can configure Vessel to apply additions only at restart. The risk is smaller than a writable Codex but of the same kind.)
8. **Sessions** — How long does a device stay signed in, and does inactivity sign it out? (Answer: configurable. The operator sets the session length and the inactivity timeout. The defaults are still open.)
9. **Power loss** — The changes in [Changing access](#changing-access) that take effect at once, such as a sign-out or a suspension, must still hold after a power cut. If the host loses power after a change takes effect but before Vessel records it, the device or user could regain access at the next start. Should Vessel record each change before it applies it?
10. **Dynamic runs** — When access is added during a run, should a dynamic run be able to route to workflow steps that were unavailable when it started, if the workflow is configured to allow it? (Answer: deferred. For now an unavailable step stays unavailable until the next run.)
11. **Suspension in the draft** — A reduction survives a restart through the draft, but suspending a user stages nothing. Should a suspension also go into the draft, or should Vessel keep it elsewhere? The mock API keeps it in force without a staged change.

## Planned API

Altar calls these operations. The mock API implements them until Vessel does. The other types, such as `User` and `Sigil`, are in the same file.

```ts
--8<-- "src/clients/web/src/lib/api/access.ts:access-api"
```

Beyond these types, the views rely on Vessel to:

- **Return the active value and the draft together** — Altar shows the narrower of the two as what is in force.
- **Name what stops** — `impact` lists the runs and workflows before the user confirms. When it fails, the dialog says so and still allows the change, so that nothing delays ending access.
- **Check every request again** — the last Owner, unique names, and who may give a permission are rules for Vessel. Altar applies them only to spare the user a refusal.
- **Report what needs attention** — the Codex status names each view that gets a dot in the sidebar, and why.

## Current API

??? info "What works today"
    Vessel has no user accounts, sign-in, or Sigils. Two bearer tokens set on the host protect Nexus: `SERVER__WEB__NEXUS_OPERATOR_TOKEN` for the [Sandbox API](../index.md#sandbox-api) and `SERVER__WEB__NEXUS_READ_TOKEN` for the [file preview](../index.md#file-preview). Anyone who holds a token can use its endpoints. Omitting a token disables them, and restarting Vessel loads a changed token. Each guard compares the `Authorization` header with its token and returns 401 otherwise:

    ```python
    --8<-- "src/backend/lychd/domain/altar/nexus/security.py"
    ```
