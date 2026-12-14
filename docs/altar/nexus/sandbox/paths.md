---
title: Paths
description: Nexus view of the folders Vessel and its jobs can read or write. Covers the folder list, the inspector for a selected folder, sharing a folder, refused requests, changing or withdrawing access, what saving does in locked and writable Codex modes, who sees a change and when, and open questions. Ends with the read-only API that exists today.
icon: material/folder-cog-outline
---

# :material-folder-cog-outline: Paths

> _Only open the doors marked for the task._

!!! summary "Introduction"
    Paths shows which folders Vessel and its jobs can open and whether they can change them. The operator shares a folder read-only or read-write, changes its access, or stops sharing it. Each change goes through the Codex, so Nexus either saves it or stages it for host approval, depending on the [configuration mode](../../../covenants/12-configuration.md#configuration-modes).

!!! note "Design draft"
    The mockups show the planned view. Today’s API is read-only and reports only the folders the operator configured. See [Current API](#current-api) for what works now.

## Purpose

The operator opens Paths to:

- check that a folder is shared before asking about its documents in [Bridge](../../bridge/index.md)
- share a new folder, or give the agent write access to a project
- withdraw access from a folder that holds private files or is no longer needed
- confirm that a change applied on the host is now active

From Paths, the operator goes to [Execution](execution.md) to see which commands can run in these folders, to Bridge to use a shared folder, or back to the [Overview](../index.md#security-status) for warnings in other sections.

## Folder list

![Paths list with four operator folders, six LychD folders, and a warning that the OS account is the effective limit](../../../assets/altar/nexus/paths-list.png)

From top to bottom, the view shows:

1. **Header** — when Nexus captured the snapshot, the Codex mode (**Locked** or **Writable**), and the enforcement state (**Verified**, **Unverified**, or **Unavailable**) from the [Sandbox](index.md) layers.
2. **Enforcement banner** — shown when the list is not the effective boundary. A native Vessel without a [Coffin](../../../sepulcher/coffin.md#sandbox-modes) checks its own file operations against the list, but code it runs can read anything its OS account can read. The banner says so and links to Execution.
3. **Shared by the operator** — the folders in `library_sources` and `work_sources`, sorted by path so that a nested folder sits under its parent.
4. **Kept by LychD** — LychD’s own folders, which the operator cannot edit here.

| Column | Content |
| --- | --- |
| Folder | Folder name and configured path. `~` is the home directory of the account Vessel runs as. |
| Access | **Read only**, **Read and write**, or **Closed**. |
| Status | The state of the rule, described below. |

| Status | Meaning |
| --- | --- |
| **Active** | Vessel loaded this rule at its last start and the folder exists. |
| **Missing** | The rule is active, but nothing exists at the path. The operator can remove the rule or restore the folder. |
| **Staged** / **Removal staged** | The change is in the locked-mode draft and is not active yet. |
| **Restart required** | Writable mode saved the change to the Codex. Vessel applies it at its next start. |
| **Out of date** | The host refused the draft because the active Codex changed after it was staged. |
| **Built in** | A LychD folder. Its access comes from the deployment, not from the operator’s lists. |

The **Kept by LychD** group lists:

- the workspace in the [Crypt](../../../covenants/13-layout.md#shared-layout) (`lab/`), read and write
- the Codex settings, read only
- the models directory, read only
- the cache, read only
- the managed database files and installed extensions, both closed

Without this group, the list would understate what the agent can reach, because the agent can always write to its workspace. In writable mode, the Codex row shows **Read and write** with a warning, because code running in Vessel can then change its own settings. [Protected installation](../../../covenants/13-layout.md#protected-installation)

## Selected folder

![Inspector for the read-write folder site, showing what it allows, enforcement per layer, its source setting, who uses it, and actions](../../../assets/altar/nexus/paths-selected.png)

Selecting a row opens the Inspector in the right panel. Selecting a row only shows information. Nothing changes until the operator confirms an action. From top to bottom, the Inspector shows:

1. **Identity** — the folder name, the full resolved path, and chips for access and status.
2. **What it allows** — the consequence in plain words, including access inherited from or overridden by a parent folder.
3. **Enforcement** — one row for each layer (Vessel checks, Coffin, Container) and when it was last checked.
4. **Source** — the setting that holds the rule (`library_sources` or `work_sources`) and when Vessel loaded it.
5. **Used by** — the Vessel service and jobs. Today every job inherits Vessel’s folders. Per-profile rules would appear here.
6. **Actions** — **Make read only** or **Make read and write**, **Open in Files**, and **Stop sharing**.

A LychD folder shows the same information without actions, plus one sentence on why LychD keeps it fixed.

The right panel keeps the tabs Altar uses everywhere: Bridge, Inspector, Terminal, Files, and Browser.

- Selecting a row switches to the Inspector without closing the Bridge conversation, which stays one click away.
- **Open in Files** opens the Files tab at the folder, as Vessel sees it.
- Escape closes the Inspector and returns focus to the selected row.
- In a narrow window, the Inspector replaces the list, and **Back** returns to the same row.

## Sharing a folder

![Share a folder dialog with the directory picker on Documents, Invoices selected, Read only chosen, and a preview of the change](../../../assets/altar/nexus/paths-add.png)

1. **Share folder** opens the dialog.
2. The operator types a path or browses to a folder. The picker uses Vessel’s permissions to list folders. It marks folders that are already shared and LychD folders, and shows hidden folders only on request.
3. The operator chooses the access. **Read only** is the default.
4. **After this change** describes the resulting access in plain words, including inherited access and whether the change will be staged or saved.
5. **Stage change** in locked mode, or **Save** in writable mode, submits the change.

If the operator picks a folder that is already shared with the other access mode, the change switches its access. Vessel checks the request again when it saves. The checks in the dialog only give early feedback.

### Refused requests

![Share a folder dialog refusing the managed database folder with an explanation and a disabled button](../../../assets/altar/nexus/paths-refused.png)

Nexus disables the button and explains the refusal next to the field:

| Request | Explanation shown |
| --- | --- |
| Empty or relative path | Use an absolute path or one that begins with `~`. |
| Nothing at the path | No folder exists at this path. |
| Filesystem root or a whole drive | Sharing the whole disk would remove the boundary. |
| Inside a closed LychD folder | LychD keeps this folder closed and says what it holds. |
| Write access to the Codex | LychD settings stay read-only to the agent. |
| Already shared with the same access | Nothing would change. The message links to the existing row. |

If `LYCHD__LIBRARY_SOURCES` or `LYCHD__WORK_SOURCES` is set, it overrides the lists. Edits made in Nexus would have no effect, so the operator group shows the variable’s name and **Share folder** is disabled.

## Changing or withdrawing access

![Stop sharing dialog showing that site stays read-only through its shared parent folder and that running jobs with write access may be stopped](../../../assets/altar/nexus/paths-remove.png)

**Make read only** and **Make read and write** use the same preview and save steps as sharing.

The **Stop sharing** confirmation shows the folder’s access before and after the change. If a parent folder stays shared, the folder remains reachable through it, and the dialog says so. An operator can also remove a **Missing** folder.

Withdrawing access affects running jobs. A job keeps running only if the launcher can verify that the withdrawn access is gone. Otherwise, the launcher stops the job and its descendants. [Withdrawing access](../../../sepulcher/processes.md#withdrawing-access) · [Job lifetime](../../../sepulcher/processes.md#job-lifetime)

## Saving

| Codex mode | What saving does | What the operator sees |
| --- | --- | --- |
| **Locked** (default) | Vessel adds the change to the deployment’s draft under `shared/`. The active Codex stays the same. | The row shows **Staged**, a banner counts the staged changes, and **Review draft** opens the draft. |
| **Writable** | Vessel validates the change and writes it to `lychd.toml`, keeping other settings and comments. | The row shows **Restart required** until Vessel loads the new rule. |

![Paths with one staged addition and one staged removal, a banner counting two staged changes, and the Inspector showing the draft](../../../assets/altar/nexus/paths-pending.png)

In locked mode:

- The operator applies the draft on the host with the [Updater](../../../covenants/12-configuration.md#applying-a-staged-edit). The Updater shows the diff, checks that the Codex has not changed since the draft was based on it, and installs every staged change together.
- **Discard this change** removes one change from the draft.
- If the active Codex changed after the draft was staged, the Updater refuses it and Nexus shows **Out of date**.

### Who sees a change, and when

| Who | When the change reaches them |
| --- | --- |
| The operator who saved | Immediately, as **Staged** or **Restart required**. |
| Other operators with Nexus access | At their next refresh. All operators share one draft per deployment. |
| Vessel’s own file checks | When Vessel starts with the applied Codex. Vessel reads the lists at startup. |
| A Coffin or container | At the next launch of Vessel or the job. The layer shows **Unverified** until its launcher reports the applied revision. [Profiles](../../../sepulcher/processes.md#service-and-job-profiles) |
| Running jobs | An added folder reaches a job only at its next launch. A withdrawn folder follows [Changing or withdrawing access](#changing-or-withdrawing-access). |
| Bridge users | Once the folder is **Active**, conversations can use it. Staged folders are not available. |

## Other states

| State | What Paths shows |
| --- | --- |
| No operator folders | The operator group says that Vessel can use only its workspace, and shows **Share folder**. The LychD group stays visible. |
| Lists set by environment | The variable’s name and a lock in the operator group. **Share folder** is disabled. |
| Codex writable | The Settings row shows **Read and write**, with a warning that links to the Overview. |
| Refresh failed | The header keeps the last capture time and adds **Could not refresh**. |
| No Nexus operator token | Paths cannot load and explains that it needs the [Nexus operator token](../index.md#sandbox-api). |

## Additions to the earlier mockups

The earlier Nexus mockups had no Paths screen. The Overview Inspector summarised the sandbox as **Ready**. These additions make the view honest about access:

- **Kept by LychD** shows reach that the configured lists omit.
- **The enforcement banner** prevents the list from reading like a guarantee on a native host without a Coffin. For the same reason, the Overview should report **Unverified** rather than **Ready** in that setup.
- **After this change** shows inherited access before saving, so a nested folder or a parent rule does not surprise the operator.
- **Staged** and the draft details show that saving in the default locked mode succeeded even though nothing is active yet.
- **Missing** catches rules that point to deleted folders.
- **Open in Files** lets the operator check what the agent will see.
- **Used by** prepares the view for per-profile rules without changing the list.

## Open questions

1. **Reload** — Vessel reads the lists at startup. Should it reload grants while running, so that an applied change needs no restart?
2. **Profiles** — the configuration has one global pair of lists, while [Sandbox](index.md) describes rules per service and job profile. Should Paths add a profile selector now or later?
3. **Widening access** — should sharing a folder read-write, or widening its access, need host approval even when the Codex is writable?
4. **LychD folders** — the API does not report them yet. Which folders belong in the group? Can the operator change `models_dir` here or only on the host?
5. **Single files** — the earlier prototype could share a single file. Should Paths allow files, or folders only?
6. **Nested rules** — a read-write folder inside a read-only parent is useful. Should a read-only rule inside a read-write parent be refused as having no effect, or be allowed as a deliberate narrowing?
7. **Picker scope** — the picker can show folder names anywhere Vessel can list them. Should it be limited to the home directory and mounted volumes?
8. **Draft lifecycle** — how does Nexus learn that the host applied or refused a draft? Can one operator discard another operator’s staged change?
9. **Who may edit** — today a single operator token guards the view. Which [Sigil](../Sigils.md) grants viewing and which grants editing?
10. **Container paths** — for a containerized Vessel, should rows show the host path, the path mounted inside the container, or both?
11. **Bridge** — should a conversation choose from the shared folders, so that Paths sets the limit and Bridge picks within it?

## Current API

??? info "What works today"
    `GET /nexus/sandbox/paths` returns the configured folders, grouped by requested access:

    ```json
    {"read_only": ["/home/magus/Documents/Contracts"], "read_write": ["/home/magus/Projects/site"]}
    ```

    Vessel builds the response from the settings loaded at startup.

    `GET /nexus/sandbox/paths/browse?path=~&hidden=false` lists up to 500 entries of an absolute directory, or of one that begins with `~`, as Vessel sees it. It returns 400 for an invalid path or a file, 404 for a missing directory, and 403 when Vessel cannot read the directory.

    Both endpoints require the [Nexus operator token](../index.md#sandbox-api). To add or remove a folder, the operator edits the configuration on the host and restarts Vessel. The planned edit flow follows the [Paths API port](../../../covenants/12-configuration.md#paths-api-port).
