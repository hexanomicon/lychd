---
title: Access
description: The full plan for the second Altar phase, covering Nexus › Users and Nexus › Sigils. Lists the decisions, folder structure, reused code, API, six checkpoints, test cases, docs to update, and what the phase leaves out.
icon: material/clipboard-account-outline
---

# :material-clipboard-account-outline: Access

> _Name the guests before opening the door._

!!! summary "Introduction"
    Altar UI, phase 2: Nexus › Access, with [Users](../nexus/access/users.md) and [Sigils](../nexus/access/sigils.md). This is the plan as approved, and all six checkpoints are built. It uses the code from [Paths](paths.md).

    The result differs in these places:

    - `users()`, `sigils()`, `items()` and `reach()` replace `list()`, and `impact()` takes any edit that can end access. [Planned API](../nexus/access/index.md#planned-api) shows the final operations.
    - The Codex status names the views that get a dot, so the sidebar needs no rule of its own.
    - `AccessEditDialog` is shared by every edit that can end access. `UserActions`, `SigilActions` and a few form controls are separate components.
    - **New Sigil** can start from nothing or from any Sigil, and a Sigil has an editable summary.
    - The side panel keeps the focus when a button disappears after its own action, in Paths as well.

## Context

Phase 1 built the Altar layout and **Paths**. It is in review as PR #42. This phase builds the next part of issue #11: **Users** (who can sign in) and **Sigils** (named sets of permissions). Both reuse the Paths list, Inspector, dialogs, staged edits and mock API.

One thing is new. In Paths every change waits for the draft. In Access, **reducing access takes effect at once** and only **additions wait**. One save can do both.

**Decisions made**

- New branch `feature/implementing-access-frontend`, created from `feature/implementing-paths-frontend`. Its PR follows once #42 merges.
- **End dates:** each Sigil has its own optional date. Add user and Edit Sigils share one picker.
- **Discarding a staged reduction** gives the access back, so its button reads **Discard and restore access**.
- **Permission checks** cover Access and Paths. `?mock=as-viewer` opens the app as someone else.
- Where a mockup and the docs text differ, the text wins. The Access mockups are older than the text: Owner is a role and not a Sigil, there are 18 permissions and not 16, default Sigils can be edited, there is no "Not included" list, and the snapshot is in the sidebar.

**Way of working:** stop after every checkpoint, show the result, and wait for a go-ahead. Commit only when told to.

## Folder structure

New files only. `src`, `mocks` and `tests` stay apart as before.

```
src/clients/web/
├── src/
│   ├── routes/nexus/users/+page.svelte, sigils/+page.svelte    thin, like paths
│   └── lib/
│       ├── api/access.ts               types and AccessApi
│       ├── components/
│       │   ├── controls/               ActionButton, CheckRow
│       │   ├── inspector/              Fold (native <details>)
│       │   └── layout/                 EmptyState
│       └── nexus/
│           ├── codex/                  StagedChangeSection, ReactorNotice, status.ts
│           └── access/
│               ├── permissions.ts      the 18 permissions by area, and can()
│               ├── rules.ts            pure functions, shared with the mock
│               ├── wording.ts          labels and preview lines
│               ├── AllowsList.svelte   "Can do" of a user = "Allows" of a Sigil
│               ├── users/              UsersView, UserRow, UserInspector, DeviceList,
│               │                       AddUserDialog, EditSigilsDialog, SigilPicker,
│               │                       SuspendDialog, SignInLinkDialog
│               └── sigils/             SigilsView, SigilRow, SigilInspector,
│                                       SigilDialog, PermissionChecklist, RemoveSigilDialog
├── mocks/
│   ├── access.ts                       Access operations
│   ├── store.ts                        session storage and failing saves, used by both views
│   └── fixtures/access.ts              Magus, Ada, Lin, Noor, Ivo and the five Sigils
└── tests/
    ├── support/nexus.ts, access.ts     shared helpers, moved out of support/paths.ts
    ├── unit/access-rules.test.ts
    └── nexus/access/                   view-users, edit-access, end-access, edit-sigils, permissions
```

## What is reused

| Existing piece | Use in Access |
| --- | --- |
| `Workspace`, `ListSection`, `ListRow`, `Loaded` | Both lists. Small additions: a button beside the page title, a hidden section heading, and a second line in the normal font |
| `InspectorHeader`, `InspectorSection`, `KeyValue`, `InspectorActions` | Both Inspectors |
| `Edit`, `Resource`, `Selection` | Unchanged |
| `Dialog`, `TextField`, `Notice`, `BeforeAfter` | All dialogs. The date field is `TextField` with `type="date"` |
| `ChangePreview` | Gets a title, so it can also say **Takes effect now** |
| `CodexEditDialog` | Gets an `effect`: waits for the draft (as today), takes effect now, or both. This sets the footer line and the button text |
| `CodexStatus`, `ReviewDraftDialog` | Show Access changes with no work per view |

**Moved out of Paths so both can use it** (Paths must behave exactly as before):

- The Inspector's staged-change section → `StagedChangeSection`
- The Reactor warning → `ReactorNotice`
- Staged, restart required and out of date labels → `codex/status.ts`
- The button-with-failure logic in `DiscardButton` → `ActionButton`, also used for **Sign out** and **Restore access**
- `mocks/session.ts` and the failing-save counter in `mocks/paths.ts` → `mocks/store.ts`

## Main design points

**One API for both views** (`src/lib/api/access.ts`), because a user needs the Sigils and a Sigil needs its holders:

```ts
list(): Promise<AccessSnapshot>               // users, sigils, named items, who can reach Altar
impact(reduction): Promise<Impact>            // devices, runs and workflows it will stop
addUser(request)      editSigils(userId, grants)
suspend(userId, { remove })     restore(userId)
signOut(userId, deviceId | "others")
createSignInLink(userId): Promise<{ url, expiresAt }>
saveSigil(request)    removeSigil(sigilId)
```

- **Access as data:** `Partial<Record<Permission, "all" | string[]>>`, so **Run workflows** can be `"all"` or a list of workflow names. Labels, areas and which permissions take items live only in `permissions.ts`.
- **`rules.ts`** holds the logic: add up a user's Sigils and skip expired ones, split an edit into what is added and what is removed, who may give a Sigil, who is the last Owner, and why a request is refused. The dialogs use it for early feedback and the mock uses it again on save, as in Paths.
- **Signed-in user:** `api.user` gets an id, the Owner role and its access. `can(user, permission)` is the one check that views use to hide actions.
- **Staged changes:** `StagedChange` gets `reduces`, true for a reduction that already applies. It sets the discard label and the dot beside **Users**. The Codex mock collects changes from each view and sends a discard to the view it belongs to.
- **Status** has two parts, as in the docs: the access (Active, Invited, Suspended, Removed) and the Codex (Staged, Restart required, Out of date). A row can show both.
- **Sample dates are relative to today**, so an end date or sign-in link never expires by itself.
- **The draft starts empty.** Ravi and Release approver from the mockups are not preloaded. They can be added in the app.

## Checkpoints

### 1. Shared groundwork and permissions
- Create the branch. Save this plan as `docs/altar/implementation/access.md` and add it to the index and navigation.
- Move the shared pieces out of Paths, and split the mock store.
- `permissions.ts`, `can()`, and the signed-in user in the API. Paths hides its actions without **Edit sandbox**.
- **You see:** Paths unchanged, all 50 tests still passing, and Paths read-only at `?mock=as-viewer`.

### 2. Users and Sigils, read only
- The access API types, fixtures, `rules.ts` and `wording.ts`.
- Both lists and both Inspectors, with every status. `AllowsList` shows areas folded, with named items below a permission.
- Links between them: from a user to a Sigil it holds, and from a Sigil to its holders.
- **You see:** two working views in the sidebar, with nothing editable yet.

### 3. Add a user and edit Sigils
- **Add user:** name, sign-in name suggested from the name, note, Sigils, Owner, and the preview of what the user will be able to do.
- **Edit Sigils** with the same `SigilPicker`. Given Sigils and later end dates are staged. Removed Sigils and earlier end dates apply at once, after showing which runs stop.
- Refusals: name already used, a Sigil the acting user may not give, Owner given by someone else, end date in the past.
- **You see:** Ravi appears as **Staged**, and removing a Sigil from Ivo shortens Ivo's **Can do** list immediately.

### 4. End access
- **Suspend**, with what stops now and **Also remove**. **Restore access** and **Discard and restore access**.
- Afterwards the Inspector shows when access ended, by whom, and which work stopped.
- **Sign out** one device or all others. **New sign-in link** shows the link once, with a copy button.
- **Suspend** is disabled with a reason for the last Owner and for the acting user's own account.
- **You see:** Noor removed and crossed out, then restored.

### 5. Create and edit Sigils
- `PermissionChecklist` by area, with **All** or **Only** named items, and **Added** and **Removed** marks.
- **New Sigil**, **Copy**, **Edit** (defaults too) and **Remove** (custom Sigils only).
- One save that removes a permission now and stages an added one.
- Refusals: name already used, a permission the acting user does not hold, no permission selected.
- **You see:** the Docs editor example from the mockup, working.

### 6. Finish
- **Only you can use this instance** at `?mock=solo`, with who can reach Altar and **Sign out other devices**.
- Restart required, expired link, out of date, and Reactor unreachable.
- The dot beside **Users**, a keyboard pass, narrow windows, and a comparison with the mockups.
- Docs, listed below.
- **You see:** a branch ready for a PR.

## Tests

UI tests click, type and read the screen, as in Paths.

| Case | Add user | Edit Sigils | Suspend or remove | Edit a Sigil |
| --- | --- | --- | --- | --- |
| Saved change is there when the view reopens | ✓ | ✓ | ✓ | ✓ |
| Cancel keeps the original | ✓ | ✓ | ✓ | ✓ |
| Failed save keeps the edit, and retry works | ✓ | ✓ | ✓ | ✓ |

Also covered: a save that both adds and removes, every refusal, the last Owner, restoring by both routes, signing out, the link shown only once, and a viewer seeing no actions in Paths, Users or Sigils. Unit tests cover adding up access, comparing access with named items, and expired Sigils. The default Sigils are checked against the docs table (11, 5 and 4 permissions).

## Docs to update in checkpoint 6

- `access/index.md`: a **Planned API** section like the one in Paths, and what discarding a reduction does.
- `access/users.md`: one end date per Sigil, and the Edit Sigils and sign-in link dialogs, which have no mockup.
- `sandbox/paths.md`: Paths now checks permissions. Its page puts **Reactor Unreachable** in the header while Users puts it in the sidebar. Both views will show it in the sidebar, with the explanation in the view.
- `covenants/15-frontend.md` and `CONTRIBUTING.md`: the permission check and the new `?mock=` states.

New open question for the docs: does a plain suspension also go into the draft? The text says reductions survive a restart through the draft, but lists nothing staged for a suspension. The mock keeps it in force without a staged change.

## Verification

At every checkpoint, from the repo root:

```sh
npm --prefix src/clients/web run check
npm --prefix src/clients/web test
npm --prefix src/clients/web run build
npm --prefix src/clients/web run dev     # /nexus/users and /nexus/sigils
```

- Compare with `users-*.png` and `sigils-*.png` in `docs/assets/altar/nexus/`, using the text where they differ.
- Check in Chrome at 1600, 1440, 1280, 900 and 640 wide, because jsdom has no layout and no modal focus.
- Break one save on purpose and confirm the tests catch it.
- Checkpoints 1 and 6: `make docs-build` and `make codespell`.

## Not in this phase

- **My access** and the rest of personal Settings, which have no written design yet.
- Real sign-in, passwords and `lychd recovery`. The mock signs in one person per scenario.
- **Open in Orb**: shown disabled, because Orb is not built.
- Live updates when someone else changes access, and Loom marking workflows as unavailable.
- The security status on the Overview, which is not built.
- Real backend calls (#26).
