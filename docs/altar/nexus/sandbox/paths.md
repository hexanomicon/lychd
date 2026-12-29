---
title: Paths
description: Which paths Vessel and its jobs can read or write, and how Nexus grants or withdraws access.
icon: material/folder-cog-outline
---

# :material-folder-cog-outline: Paths

> _Knock and it shall be opened._

!!! summary "Introduction"
    Paths shows which paths Vessel and its jobs can open and whether they can change them. The Magus shares a path read-only or read-write, changes its access, or stops sharing it. Each change goes through the Codex, so Nexus either saves it or stages it for host approval, depending on the [configuration mode](../../../covenants/12-configuration.md#configuration-modes).

    Only paths listed here can be mounted into any container: Vessel, a Soulstone's Tomb, PostgreSQL, or any other. Paths therefore shows the whole attack surface on the host.

    Altar shows the paths that Vessel reports. Vessel can save changes in writable mode, but Altar does not send them yet, so its sharing dialogs work only on the mock API. [Current API](#current-api) covers what works now, and [Planned API](#planned-api) what the view needs. The mockups came first, so the text is right where they differ.

From Paths, the Magus goes to [Execution](execution.md) to see which commands can run in these paths, to Bridge to use a shared path, or back to the [Overview](../index.md#security-status) for warnings in other sections.

## Path list

![Paths list with four operator folders, six LychD folders, and a warning that the OS account is the effective limit](../../../assets/altar/nexus/paths-list.png)

From top to bottom, the view shows:

1. **Header** — the enforcement state (**Verified**, **Unverified**, or **Unavailable**) from the [Sandbox](index.md) layers.
2. **Shared by the operator** — the paths in `library_sources` and `work_sources`, sorted by path so that a nested path sits under its parent.
3. **Kept by LychD** — LychD’s own paths, which the Magus cannot edit here.

The snapshot time, the Codex mode, and staged changes appear in the Nexus sidebar, as in [Users](../access/users.md#user-list).

The Vessel container enforces the list, so a shared path is the boundary. A native Vessel without a [Coffin](../../../sepulcher/coffin.md#sandbox-modes) checks only its own file operations against the list, and code it runs can read anything its OS account can read. Paths shows no banner for this case. The Overview reports **Unverified** rather than **Ready** in that setup.

| Column | Content |
| --- | --- |
| Path | The name and the configured path. A path that ends in `/` (`\` on Windows) is a directory, and any other path is a file. `~` is the home directory of the account Vessel runs as. When the mount path differs from the host path, it follows the host path after `→`. |
| Access | **Read only**, **Read and write**, or **Closed** for a LychD path that nothing may open. A staged change of access appears below the access in force. |
| Mounted in | Every container that can reach the path: Vessel, a Soulstone's Tomb by name and class, or PostgreSQL for its data directory. A narrow list leaves this column out, and the Inspector always shows it. |
| Status | The state of the rule, described below. |

| Status | Meaning |
| --- | --- |
| **Active** | Vessel has loaded this rule and the path exists. |
| **Missing** | The rule is active, but nothing exists at the path. The Magus can remove the rule or recreate what was there. |
| **Staged** / **Removal staged** | The change is in the locked-mode draft and is not active yet. |
| **Restart required** | Writable mode saved the change, and the deployment applies changes only at restart. [Saving changes](../index.md#saving-changes) |
| **Out of date** | The host refused the draft because the active Codex changed after it was staged. |
| **Built in** | A LychD path. Its access comes from the deployment, not from the Magus’s lists. |

Beyond the row statuses, the whole view can be in one of these states:

| State | What Paths shows |
| --- | --- |
| Codex writable | The Settings row shows **Read and write**, with a warning that links to the Overview. |
| Reactor unreachable | Reactor reports changes, so Paths keeps the last known state, shows **Reactor Unreachable** in the sidebar, and cannot confirm that a change took effect. |

The **Kept by LychD** group lists:

- the workspace in the [Crypt](../../../covenants/13-layout.md#shared-layout) (`lab/`), read and write
- the Codex settings, read only
- the default models directory, read only. The Magus can change it here. A Soulstone's Quadlet can mount a model from another absolute path, which must also be listed in Paths.
- the cache, read only
- the managed database files and installed extensions, both closed

Without this group, the list would understate what the agent can reach, because the agent can always write to its workspace. In writable mode, the Codex row shows **Read and write** with a warning, because code running in Vessel can then change its own settings. [Protected installation](../../../covenants/13-layout.md#protected-installation)

## Selected path

![Inspector for the read-write folder site, showing what it allows, enforcement per layer, its source setting, who uses it, and actions](../../../assets/altar/nexus/paths-selected.png)

Selecting a row opens the Inspector in the right panel. Selecting a row only shows information. Nothing changes until the Magus confirms an action. From top to bottom, the Inspector shows:

1. **Identity** — the path name, the full resolved path, and chips for access and status.
2. **What it allows** — the consequence in plain words, including access inherited from or overridden by a parent directory.
3. **Enforcement** — one row for each layer (Vessel checks, Coffin, Container) and when it was last checked.
4. **Source** — the setting that holds the rule (`library_sources` or `work_sources`) and when Vessel loaded it.
5. **Used by** — the containers that mount the path, the Vessel service, running jobs, and Loom workflows that need it. Today every job inherits Vessel’s paths, so this shows only Vessel.
6. **Actions** — **Make read only** or **Make read and write**, **Open in Files**, and **Stop sharing**.

A path with a staged change also shows the active and the draft access, who staged the change and when. Its actions are **Discard this change** and **Review draft** until the draft is applied or the change is discarded.

A LychD path shows the same information without actions, plus one sentence on why LychD keeps it fixed. A user without **Edit sandbox** sees no actions on any path. [Where Nexus checks permissions](../access/sigils.md#where-nexus-checks-them)

The right panel keeps the tabs Altar uses everywhere: Bridge, Inspector, Terminal, Files, and Browser.

- Selecting a row switches to the Inspector without closing the Bridge conversation, which stays one click away.
- **Open in Files** opens the Files tab at the path, as Vessel sees it.
- Escape closes the Inspector and returns focus to the selected row.
- Saving or discarding a change keeps the focus in the right panel, even when the button that had it disappears.
- In a narrow window, the Inspector replaces the list, and **Back** returns to the same row.

## Sharing a path

![Share a folder dialog with the directory picker on Documents, Invoices selected, Read only chosen, and a preview of the change](../../../assets/altar/nexus/paths-add.png)

1. **Share path** opens the dialog.
2. The Magus types a path or browses to a path. A containerized Vessel cannot see host paths that are not mounted into it, so the picker asks Reactor to list them through a [host grant](../../../covenants/10-privilege.md#decision). Reactor lists only what the OS account that runs Vessel can read. It marks paths that are already shared and LychD paths, and shows hidden directories only on request.
3. The Magus chooses the access. **Read only** is the default. **Mount as** sets the path inside containers. It defaults to the same path as on the host and can be edited.
4. **After this change** describes the resulting access in plain words, including inherited access and whether the change will be staged or saved.
5. **Stage change** in locked mode, or **Save** in writable mode, submits the change. Next to the button, a colored icon and one line state the outcome: **The Codex is locked, so this change is staged** or **The Codex is writable, so this change is saved**.

If the Magus picks a path that is already shared with the other access mode, the change switches its access. **Mount as** then starts with the path’s current value. Emptying it returns the path to its host location. Vessel checks the request again when it saves. The checks in the dialog only give early feedback. When Reactor cannot list directories, the Magus can still type a path, and the dialog says that it is not checked yet.

### What cannot be shared

![Share a folder dialog refusing the managed database folder with an explanation and a disabled button](../../../assets/altar/nexus/paths-refused.png)

The picker marks these paths and cannot select them, so the Magus never reaches an error. A typed path that matches one keeps the submit button disabled. The reasons:

| Choice | Why it is unavailable |
| --- | --- |
| Empty or relative path | Use an absolute path or one that begins with `~`. |
| Nothing at the path | No path exists at this path. |
| Filesystem root or a whole drive | Sharing the whole disk would remove the boundary. |
| Inside a closed LychD path | LychD keeps this path closed and says what it holds. |
| Another path from **Kept by LychD** | LychD sets its access. The message links to the existing row. |
| Write access to the Codex | LychD settings stay read-only to the agent. |
| Already shared with the same access | Nothing would change. The message links to the existing row. |
| Relative path in **Mount as** | Containers need an absolute path. |
| Another path is already mounted there | A container can mount only one path at each place. This also covers a path without **Mount as**, which uses its host path. |

## Changing or withdrawing access

![Stop sharing dialog showing that site stays read-only through its shared parent folder and that running jobs with write access may be stopped](../../../assets/altar/nexus/paths-remove.png)

**Make read only** and **Make read and write** use the same preview and save steps as sharing.

The **Stop sharing** confirmation shows the path’s access before and after the change. If a parent directory stays shared, the path remains reachable through it, and the dialog says so. The Magus can also remove a **Missing** path.

Withdrawing access can stop work, so the confirmation lists what depends on the path:

- **Running jobs** that use it. A job keeps running only if the launcher can verify that the withdrawn access is gone. Otherwise, the launcher stops the job and its descendants. [Withdrawing access](../../../sepulcher/processes.md#withdrawing-access) · [Job lifetime](../../../sepulcher/processes.md#job-lifetime)
- **Loom workflows** with steps that need it. Stopping a job does not stop its workflow from starting it again, so Loom marks those steps as unavailable until the Magus changes the workflow or shares the path again.

## Saving

Saving follows [Saving changes](../index.md#saving-changes).

![Paths with one staged addition and one staged removal, a banner counting two staged changes, and the Inspector showing the draft](../../../assets/altar/nexus/paths-pending.png)

### Who sees a change, and when

| Who | When the change reaches them |
| --- | --- |
| The Magus who saved | Immediately, as **Staged**, or as saved in writable mode. |
| Other people: Magi with **View Nexus** and Bridge users | Immediately in Nexus if their Sigils allow it. Bridge conversations can use a path only once it is **Active**. |
| Enforcement: Vessel's file checks, a Coffin or container, and running jobs | Once the change is applied. Vessel's checks follow its reload, or its next start in restart-only mode. A Coffin, a container, or a job gets the path at its next launch, and the layer shows **Unverified** until its launcher reports the applied revision. A withdrawn path follows [Changing or withdrawing access](#changing-or-withdrawing-access). [Profiles](../../../sepulcher/processes.md#service-and-job-profiles) |

## Open questions

1. **Reload** — Vessel reads the lists at startup. Should it reload grants while running, so that an applied change needs no restart? (Answer: yes, by default. Reactor watches the Codex and tells Vessel when a Rune changes, and Vessel reads and writes Runes at runtime. The operator can configure restart-only, as [When a change takes effect](../../../covenants/12-configuration.md#when-a-change-takes-effect) describes.)
2. **Profiles** — the configuration has one global pair of lists, while [Sandbox](index.md) describes rules per service and job profile. Should Paths add a profile selector now or later? (Answer: later. A profile will be a named group of preset paths that can be applied to Vessel, a Tomb, or another container, and swapped in or out as a group.)
3. **Widening access** — should sharing a path read-write, or widening its access, need host approval even when the Codex is writable? (Answer: no. A writable Codex means the operator accepted direct changes, so widening is saved like any other change.)
4. **LychD paths** — the API does not report them yet. Which paths belong in the group? Can the Magus change `models_dir` here or only on the host? (Answer: the group shows every LychD directory and every shared path. `models_dir` is the default and can be edited here, and a Quadlet can override it with an absolute path.)
5. **Single files** — the earlier prototype could share a single file. Should Paths allow files, or folders only? (Answer: both. Paths covers files and directories, and a trailing `/` (`\` on Windows) marks a directory.)
6. **Nested rules** — a read-write path inside a read-only parent is useful. Should a read-only rule inside a read-write parent be refused as having no effect, or be allowed as a deliberate narrowing? (Answer: allowed. The rule on the nearer path overrides its parent in both directions, so a read-only path inside a read-write parent is a deliberate narrowing.)
7. **Picker scope** — the picker can show path names anywhere Vessel can list them. Should it be limited to the home directory and mounted volumes? (Answer: the picker lists through Reactor, limited to what the OS account that runs Vessel can read, as [Sharing a path](#sharing-a-path) describes.)
8. **Draft lifecycle** — how does Nexus learn that the host applied or refused a draft? Can one Magus discard another Magus’s staged change? (Answer: Reactor watches the Codex and `shared/` and tells Vessel when a draft is applied, as [When a change takes effect](../../../covenants/12-configuration.md#when-a-change-takes-effect) describes. Any Magus with **Edit sandbox** can discard any staged Paths change, because the draft is shared by the instance.)
9. **Container paths** — for a containerized Vessel, should rows show the host path, the path mounted inside the container, or both? (Answer: the host path. Containers mount a path at the same location by default, and a row shows the mount path only when **Mount as** changed it.)
10. **Bridge** — should a conversation choose from the shared paths, so that Paths sets the limit and Bridge picks within it? (Answer: no. Every path allowed in Paths binds every operation, and a conversation cannot narrow or change the set.)
11. **Workflow paths** — the withdrawal warning and **Used by** need Loom steps to declare the paths they use. How does a step declare one, and does Loom check it before a run?
12. **Extensions** — which containers mount the installed extensions? The row needs an answer for **Mounted in**, and the mock API shows none.

## Planned API

Altar needs these operations. The mock API implements all of them. Vessel implements them without `mountPath`, and saves only in writable mode.

```ts
--8<-- "src/clients/web/src/lib/api/paths.ts:paths-api"
```

Beyond these types, locked mode relies on Vessel to:

- **Return active rules and the draft together** — each row keeps the access in force and carries its staged change, including the access a removed path keeps through its parent.
- **Discard one change** — [Saving changes](../index.md#saving-changes) needs an operation that removes a single change from the draft and leaves the others.

## Current API

??? info "What works today"
    `GET /nexus/sandbox/paths` returns the home directory, every path, and the enforcement state. The paths are those in `library_sources` and `work_sources`, then LychD’s own. Vessel resolves links first, so two names for one place appear once, and a path in both settings is read-only. An entry looks like this:

    ```json
    {
      "name": "site",
      "path": "~/Projects/site/",
      "resolvedPath": "/home/magus/Projects/site/",
      "owner": "operator",
      "access": "read-write",
      "status": "active",
      "mountedIn": ["Vessel"],
      "usedBy": ["Vessel"],
      "setting": "work_sources",
      "loadedAt": "2026-12-29T10:12:00Z"
    }
    ```

    Vessel reads `lychd.toml` again when the file has changed, so a saved path or an edit by hand is in force at the next request. If an edit makes the file invalid, Vessel logs the error and keeps the last valid settings. Enforcement is always `unverified`, because nothing checks the layers yet. Installed extensions are missing from the list until the [layout](../../../covenants/13-layout.md#shared-layout) gives them a directory.

    `GET /nexus/sandbox/paths/browse?path=~&hidden=false` lists up to 500 entries of an absolute directory, or of one that begins with `~`, as Vessel sees it. It returns 400 for an invalid path or a file, 404 for a missing directory, and 403 when Vessel cannot read the directory.

    `PUT /nexus/sandbox/paths` shares a file or directory, or changes its access. The body holds the `path`, absolute or beginning with `~`, and the `access`, `read-only` or `read-write`. `DELETE /nexus/sandbox/paths?path=` stops sharing a path, even one that no longer exists. Both answer 204 and change only the two lists in `lychd.toml`, so other settings and comments stay.

    Vessel expands `~` and resolves links before it checks a path against [What cannot be shared](#what-cannot-be-shared), so a link cannot open a closed path. It also refuses a directory that contains a closed path, such as the whole home directory. A refusal saves nothing, and its `detail` names the reason:

    | Status | Reason |
    | --- | --- |
    | 400 | The path is relative, or Vessel finds no file or directory there. |
    | 403 | LychD protects the path, or it is a whole disk. |
    | 409 | The Codex is locked, `lychd.toml` is invalid or cannot be written, or environment variables override the two lists. |

    All endpoints require the [Nexus operator token](../index.md#sandbox-api), and the [Codex status](../index.md#sandbox-api) reports whether Vessel may save. Altar hides the actions that change a path until it sends them to Vessel. Saving in locked mode follows the [Paths API port](../../../covenants/12-configuration.md#paths-api-port).
