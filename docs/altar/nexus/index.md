---
title: Nexus
description: The operator’s view of a Vessel instance, its security status, and the entry to Sandbox, Animators, and Access.
icon: material/lan
---

# :material-lan: Nexus

> _Know what the host permits._

!!! summary "Introduction"
    Nexus is the operator’s view of a Vessel instance. It shows the active settings and which protections the host has verified. [Sandbox](sandbox/index.md) covers the folders and commands that Vessel and its jobs may use, [Animators](animators/index.md) the models that can answer, and [Access](access/index.md) the people who can use the instance.

## Saving changes

Every edit in Sandbox, Animators, and Access is a Codex edit, so the [configuration mode](../../covenants/12-configuration.md#configuration-modes) decides what saving does. Each section adds only its own exceptions.

| Codex mode | What saving does | What the row shows |
| --- | --- | --- |
| **Locked** (default) | Vessel adds the change to the one draft per deployment under `shared/`. The active Codex stays the same until the host applies the draft with the [Updater](../../covenants/12-configuration.md#applying-a-staged-edit). | **Staged**. The Nexus sidebar counts staged changes and opens **Review draft**, where **Discard this change** removes one. |
| **Writable** | Vessel validates the change and writes it to the Codex, keeping other settings and comments. | **Active** once Vessel reloads, or **Restart required** where the deployment applies changes only at restart. |

While the mode is unknown, because it is still loading or could not be loaded, Nexus blocks saving. After a failed load, the dialog offers a retry.

While a save is running, the dialog cannot be closed, because a request that was sent cannot be taken back. If the save fails, the dialog explains why and can be cancelled again.

When a view cannot be loaded again after a save, it keeps the last known values, warns that they may be out of date, and offers a retry.

If the active Codex changed after the draft was staged, the Updater refuses it and the rows show **Out of date**. [When a change takes effect](../../covenants/12-configuration.md#when-a-change-takes-effect)

## Instance overview

![Instance overview](../../assets/altar/nexus/instance-overview.png)

### Security status

The planned overview shows a compact count of warnings and links to the affected sections. Each section shows an indicator beside its title. The detail belongs next to the affected setting and gives the observed state, its consequence, and the next step. Hover or keyboard focus shows a short explanation. The indicator can also be opened with a click, a tap, or the keyboard. Text identifies the state alongside the icon.

The host reports effective permissions and process isolation. Nexus labels settings that describe intended behavior as **Configured** and marks evidence that is missing or stale as **Unverified**. The report helps the operator inspect an instance. The host enforces the boundary.

| Area | What Nexus shows |
| --- | --- |
| Configuration | The active Codex is read-only to Vessel by default. **Writable** warns that code running in Vessel can change the active Codex. The operator changes the mode through the host CLI and Nexus shows the effective mode after Vessel starts with those permissions. For locked deployments, the planned host CLI reviews and applies staged edits. [Configuration modes](../../covenants/12-configuration.md#configuration-modes) · [Applying a staged edit](../../covenants/12-configuration.md#applying-a-staged-edit) |
| Execution | Show the runtime, effective sandbox, and OS identity. Warn when native Vessel runs without a sandbox and explain the reach of its account, especially when it runs as the operator. [Execution](sandbox/execution.md) · [Isolation](../../covenants/09-security.md#decision) |
| Credentials | Show all known managed credential types, the services that can access them, and where that access is granted, such as a runtime environment, a credential mount, or a proxy. Show metadata only. Warn when required isolation is absent. Mark access that the host cannot verify as **Unverified**. [Credential access](../../covenants/09-security.md#credential-access) |
| Host installation | Flag a Reactor or administrative CLI installation that Vessel can modify as a serious failure. Keep the distinction visible between an editable source mirror and the protected code that runs on the host. A proposed update goes through host confirmation before activation. [Protected installation](../../covenants/13-layout.md#protected-installation) · [Approval](../../covenants/25-hitl.md#decision) |

[Animators](animators/index.md#security-status) and [Access](access/index.md#security-status) describe what their views add to this status, including the **Network** and **Egress** areas.

## File preview

`GET /nexus/files` reads a UTF-8 file of up to 64 KiB from an absolute `path`. The operator [shares the file or a directory above it](sandbox/paths.md#current-api) and supplies a dedicated bearer token through `SERVER__WEB__NEXUS_READ_TOKEN`. Changed grants apply to the next request. A missing or incorrect token returns 401. A path that is not shared returns 403.

## Sandbox API

`SERVER__WEB__NEXUS_OPERATOR_TOKEN` enables the [Paths](sandbox/paths.md), [Execution](sandbox/execution.md), and Codex status endpoints. The directory picker can reveal directory names anywhere Vessel can list them, and in writable mode the token can share paths. Give it only to operators who may do both. The file preview uses its own credential.

`GET /nexus/codex` reports the [configuration mode](../../covenants/12-configuration.md#configuration-modes). It is `locked` unless Vessel starts with `LYCHD_CODEX_MODE=writable` and can write to the Codex directory. The variable stays outside the Codex, so that a saved setting cannot unlock it. In writable mode, Vessel saves changes to [Paths](sandbox/paths.md#current-api). It refuses them in locked mode until drafts exist.
