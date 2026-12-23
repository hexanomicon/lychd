---
title: Configuration
description: Why the Codex is locked by default, how the operator selects writable mode, and how the Updater applies a staged Nexus edit.
icon: material/cog-box
---

# :material-cog-box: Configuration

> _Only the keeper may change the seal._

!!! summary "Introduction"
    Operators can edit a Codex draft in Nexus while Vessel continues to use the active configuration. A developer can also choose to allow direct writes to the Codex Vessel consumes.

## Requirements

1. **Deployment controls write access** — the host selects which configuration Vessel can write. In locked mode, Vessel can submit proposals and the operator controls activation.
2. **Separate ownership** — the application stores personal preferences independently of deployment definitions and grants.
3. **Consistent activation** — a protected edit applies to the revision the operator reviewed. Related changes become active together.

## Decision

### Configuration modes

| Mode | What Nexus saves | What takes effect |
| --- | --- | --- |
| **Locked (RO, default)** | Nexus saves edits to a draft under `shared/` and displays them separately from the active values. | Vessel keeps using the active Codex. The operator applies the draft through the planned host CLI. |
| **Writable (RW, opt-in)** | Vessel validates the edit and writes directly to the active Codex. | Vessel reads the updated settings the next time it loads the configuration. Code running in Vessel can also write to this Codex. |

For R1, the operator can lock or unlock the Codex through host deployment tooling before the next start. The choice lives in protected deployment settings outside the Codex. The launcher enforces it through mounts, OS permissions, or a sandbox, and Nexus reports the [effective mode](../altar/nexus/index.md#security-status). The host controls installed launch definitions, Reactor’s grants, and the code it executes in both modes. [Deployment definitions](08-services.md#deployment-definitions)

A typical deployment starts writable while the operator sets it up and adds people, then locks the Codex once the setup is stable. Locking stays the default because in writable mode code running in Vessel can grant itself access or paths.

For the first version, the host stops Vessel before switching modes and starts a new process or recreates the container with the new permissions. To lock after a writable session, the operator reviews the changes against a protected baseline or restores the last approved copy. The chosen copy becomes the locked revision. Before accepting work in locked mode, verify under Vessel’s effective permissions that it can read the Codex and write proposals, and that attempts to edit or replace active files fail. [Filesystem layout](13-layout.md#protected-installation)

For R2, Altar saves preferences such as appearance in user-owned application state. An operation within an existing grant, such as selecting a permitted model by ID, uses that grant directly. Adding a host mount or increasing its access changes the deployment definition. [Model activation](10-privilege.md#model-activation)

### When a change takes effect

Vessel reloads the active Codex when it changes, so a saved or applied edit needs no restart. To shrink the attack surface, the operator can set restart-only in the protected deployment settings, beside the Codex mode, so that code running in Vessel cannot switch it off. A reload changes only what Vessel itself checks. A container mount, a Coffin, or a service definition takes effect at the next launch, or after host approval.

Reactor watches the Codex, `shared/`, and the shared folders with the platform's file-change API: inotify on Linux, FSEvents on macOS, and `ReadDirectoryChangesW` on Windows. When a TOML file changes or the host applies a draft, Reactor tells Vessel over its socket, and Nexus updates without a refresh.

### Applying a staged edit

For R3, Nexus keeps one editable draft per deployment so operators can collect changes before applying them. The first Updater operation is a small host CLI command. It copies the selected draft from `shared/` to protected storage, validates the candidate, and shows its diff against the active revision. The command handles the draft as data and resolves the destination from the protected deployment. After confirmation, it rechecks the base revision and installs the displayed copy as one operation. An invalid proposal, a declined confirmation, or a stale base leaves the active Codex in place. Nexus reads the active values separately from the draft. [Approval and activation](25-hitl.md#decision)

### Paths API port

The two write paths in [PR #9](https://github.com/hexanomicon/lychd/pull/9) update the active file directly. The port validates a candidate in both modes. Writable mode saves the candidate to the active Codex. Locked mode stages it for host approval.

| Function in the reviewed PR | Behavior in the port |
| --- | --- |
| [`NexusController.share()`](https://github.com/hexanomicon/lychd/blob/b6b25422a2b506a3ecee5512d7b6b8cea1aaea4f/src/lychd/api/nexus/controller.py#L82) | Request the path and access mode for the selected profile. Report whether the edit was saved or staged. |
| [`NexusController.unshare()`](https://github.com/hexanomicon/lychd/blob/b6b25422a2b506a3ecee5512d7b6b8cea1aaea4f/src/lychd/api/nexus/controller.py#L105) | Request removal of the explicit rule and show the access the profile would inherit. |
| [`grant()`](https://github.com/hexanomicon/lychd/blob/b6b25422a2b506a3ecee5512d7b6b8cea1aaea4f/src/lychd/domain/sandbox/grants.py#L58) | Validate the requested grant against the selected profile and prepare its candidate change. |
| [`revoke()`](https://github.com/hexanomicon/lychd/blob/b6b25422a2b506a3ecee5512d7b6b8cea1aaea4f/src/lychd/domain/sandbox/grants.py#L90) | Identify the explicit rule to remove and evaluate the resulting candidate policy. |
| [`add_entry()`](https://github.com/hexanomicon/lychd/blob/b6b25422a2b506a3ecee5512d7b6b8cea1aaea4f/src/lychd/config/settings_file.py#L171) | Apply the addition or mode change to the candidate document. Preserve unrelated settings and comments. |
| [`remove_entry()`](https://github.com/hexanomicon/lychd/blob/b6b25422a2b506a3ecee5512d7b6b8cea1aaea4f/src/lychd/config/settings_file.py#L200) | Remove matching entries from the candidate document and report whether it changed. |
| [`_save()`](https://github.com/hexanomicon/lychd/blob/b6b25422a2b506a3ecee5512d7b6b8cea1aaea4f/src/lychd/config/settings_file.py#L135) | Replace the active file atomically. In locked mode, the write runs under host authority after approval. |
