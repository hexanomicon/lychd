---
title: Soulstones
description: Nexus design for local model engines. Covers the Soulstone list grouped by shared GPU, the Inspector for a selected Soulstone, switching which Soulstone holds the GPU and what happens to active work, adding a Soulstone and editing its model file, port, and GPU, the fields only the host can change, what saving needs, other states such as a missing model file or an unreachable Reactor, and open questions.
icon: material/campfire
---

# :material-campfire: Soulstones

> _The fire is kept in the operator's own hearth._

!!! summary "Introduction"
    A Soulstone runs a model on this machine with an engine such as llama.cpp. The Soulstones view lists them, shows which ones share a GPU, and lets the operator switch which one runs, add one, or change its model. Reactor performs every start and stop on the host. [Switching Soulstones](../../../sepulcher/reactor.md#switching-soulstones)

!!! note "Design draft"
    The mockups show the planned view. Labels and saving rules shared with Portals are defined in [Animators](index.md). See [Current API](index.md#current-api) for what exists now.

## Purpose

The operator opens Soulstones to:

- see which local model answers now and which one Bridge uses by default
- switch the GPU to another model, for example from a chat model to a coding model
- turn a model file from the models folder into a new Soulstone
- change a Soulstone's model file, port, or GPU
- find out why a Soulstone failed to start

From Soulstones, the operator goes to [Paths](../sandbox/paths.md) to check the models folder, to the Terminal tab for an engine's log, to [Bridge](../../bridge/index.md) once a model is **Ready**, or to [Portals](portals.md) for remote models.

## Soulstone list

![Soulstones list with qwen Ready and default, qwen-coder Stopped on the same GPU, nomic-embed Ready on the CPU, and bge-rerank Failed with a missing model file](../../../assets/altar/nexus/soulstones-list.png)

From top to bottom, the view shows:

1. **Header** — when Nexus captured the snapshot, the Codex mode, and **Reactor** as **Connected** or **Unreachable**. Without Reactor, the list stays visible but nothing can start, stop, or switch.
2. **Share one GPU** — Soulstones configured to conflict on the same GPU. One runs at a time, and a switch stops the one that runs.
3. **Run alongside** — Soulstones that no switch stops, such as an embedding model on the CPU.
4. **Add Soulstone** — opens the form described in [Adding and editing](#adding-and-editing).

| Column | Content |
| --- | --- |
| Soulstone | The name, the **Default** badge, and the model file. |
| Runs as | **Container** or **Native**, the engine, and the GPU or **CPU only**. |
| Readiness | The [readiness label](index.md#readiness) and, when needed, the [configuration status](index.md#configuration-status). |
| Checked | The time of the last readiness check. |

The groups follow the configured conflicts. A shared device name alone does not place two Soulstones in one group.

## Selected Soulstone

![Inspector for qwen showing its model, container and endpoint, the GPU it shares with qwen-coder, recent switches, and actions](../../../assets/altar/nexus/soulstones-selected.png)

From top to bottom, the Inspector shows:

1. **Identity** — the name, the Rune path, the readiness and configuration chips, and **Default**.
2. **What it serves** — the model file, its use (chat, embeddings, or reranking), and whether Bridge uses it by default.
3. **Where it runs** — the image digest or **Native**, the engine, the endpoint on host loopback, the GPU, and the folders it mounts. By default, a Soulstone mounts the models folder read only. [Networking](../../../covenants/08-services.md#networking)
4. **Shares the GPU with** — the Soulstones that a switch to or from this one would stop.
5. **Recent switches** — the latest switches that started or stopped it, who requested each, and the outcome.
6. **Actions** — **Switch to this** for a **Stopped** or **Not loaded** Soulstone, **Stop**, **Edit**, **Make default**, **View log**, and **Remove**.

**View log** opens the Terminal tab at the engine's log. On macOS and Windows, a failed start also leaves a system event that names the log. [Differences](../../../deployments/platform-differences.md)

## Switching

![Switch confirmation listing what stops and starts, one Bridge reply to finish first, a warning that qwen is the Bridge default, and a disabled option to interrupt active work](../../../assets/altar/nexus/soulstones-switch.png)

**Switch to this** opens a confirmation that shows the Soulstone that starts and the one that stops, the active work that will finish first, and a warning when the outgoing Soulstone is the Bridge default. No setting changes, because Reactor uses the approved service definition. [Model activation](../../../covenants/10-privilege.md#model-activation)

After confirmation, Reactor switches in four steps:

1. The outgoing Soulstone stops taking new work, and its active work finishes. If that takes longer than the drain timeout, the outgoing Soulstone keeps running, Nexus reports it as busy, and nothing starts.
2. Reactor stops the outgoing Soulstone and confirms that it released the GPU.
3. Reactor starts the requested Soulstone from its approved service definition.
4. The row turns **Ready** once the model answers a check.

![Soulstones during a switch, with a banner at the step Starting qwen-coder, qwen Stopped, qwen-coder Starting, and the switch request in the Inspector](../../../assets/altar/nexus/soulstones-switching.png)

During the switch, a banner shows the current step, the rows show **Stopping** and **Starting**, and the Inspector of the incoming Soulstone shows the request. Other operators see the same banner after their next refresh. A second switch on the same GPU waits until the first one ends.

**Interrupt active work** skips the drain. It needs a separate force grant for the affected models, which only the local operator holds by default.

If the connection drops during a switch, Nexus asks Reactor for the Soulstone's state instead of sending the request again.

A workflow run can also request the switch its steps need. **Run workflows** allows this without **Switch Soulstones**, because only a user with **Edit workflows** chooses which Soulstone a step uses. The switch waits for active work to finish, and its entry in **Recent switches** names the run and links to [Orb](../../orb/index.md).

**Stop** uses the same drain and confirmation, with nothing started afterwards.

The table in [Who sees a change](index.md#who-sees-a-change) shows when other operators, Bridge users, and running work notice a switch.

## Adding and editing

![Edit qwen-coder dialog with a larger model file selected from the models folder, the port and GPU, the fields set on the host, and a preview of the staged change](../../../assets/altar/nexus/soulstones-edit.png)

**Add Soulstone** and **Edit** open the same form.

| Field | In Nexus | Reason |
| --- | --- | --- |
| Name | When adding | It becomes part of the service ID, so it stays fixed. |
| Description | Yes | Only operators see it. |
| Model file | Yes, from the models folder | The Soulstone reads models through its read-only mount of that folder. |
| Host port | Yes | It must be free on host loopback and unique across all Runes. |
| GPU | Yes, from the devices the host reports | The host must provide any GPU the engine requires. |
| Engine | When adding, from the engine presets LychD supports | Each preset supplies a pinned image and its arguments. Another engine needs a new Soulstone. |
| Image, arguments, and mounts | No, only on the host | They decide which code runs and what it can read. A change needs fresh host approval. [Deployment definitions](../../../covenants/08-services.md#deployment-definitions) |

**After this change** describes the result before saving: the model that loads at the next start, whether the service definition changes, and whether the change will be staged or saved. When the new model file is larger than the current one, it says that LychD does not check GPU memory before a start.

Nexus disables the save button and explains a refusal next to the field:

| Request | Explanation shown |
| --- | --- |
| Name already used | Names are unique across Soulstones and Portals. The message links to the existing Animator. |
| Port already reserved | Another Rune or the server uses this port. |
| Model file outside the models folder | Soulstones read models only from the models folder. The host can mount another folder. |
| No model file | Choose the file the engine loads. |

## Saving

Rune edits follow [Saving](index.md#saving). For a Soulstone:

- A change to the model file, port, or GPU changes the service definition, so the host approves it in both Codex modes. In writable mode, the row shows **Awaiting host** until then.
- Until the host installs the new definition, Reactor keeps starting the Soulstone with the approved one.
- A new Soulstone appears as **Staged**. Nexus cannot switch to it before the host installs it.
- A description change needs no host approval.

## Other states

![Soulstones with no entries, offering Add Soulstone and Connect a Portal, and listing two model files found in the models folder](../../../assets/altar/nexus/soulstones-empty.png)

| State | What Soulstones shows |
| --- | --- |
| No Soulstones | **No Soulstone yet**, with **Add Soulstone**, **Connect a Portal**, and the model files found in the models folder. |
| Model file missing | **Failed** and **Missing**. The Inspector names the expected file. **Edit** picks another one. |
| Reactor unreachable | **Reactor Unreachable** in the header. Switching and stopping are disabled. Rows keep their last check times. |
| Active work did not finish | The banner reports the outgoing Soulstone as busy. It stays **Ready**, and nothing starts. |
| Start failed | **Failed** with the reason from Reactor and **View log**. Reactor leaves the Soulstone it stopped offline. [Switching Soulstones](../../../sepulcher/reactor.md#switching-soulstones) |
| Placement unavailable | **Unavailable** when the host has no launcher for the Soulstone's placement. The message links to [Execution](../sandbox/execution.md). |
| Refresh failed | The header keeps the last capture time and adds **Could not refresh**. |

## Additions to the earlier mockups

- **Share one GPU** shows which Soulstones a switch stops before the operator starts one.
- **The switch confirmation** names the work that must finish and warns when the Bridge default stops.
- **Recent switches** keeps each switch next to the Soulstone it changed.
- **Fields set on the host** stay visible but locked, so the operator knows where to change them.
- **The GPU memory note** admits that LychD does not check whether a larger model fits.
- **The empty state** turns model files already in the models folder into a first step.

## Open questions

1. **Conflicts** — Where are conflicts declared? `[lychd].alliances` names groups that may run together, but no Rune field places a Soulstone in a group yet.
2. **GPU memory** — Should Nexus estimate whether a model fits before a switch or an edit?
3. **Model files** — Can Nexus download models into the models folder, or does that belong to Settings?
4. **Several models** — An engine that loads models on demand serves more than one model per Soulstone. How does its row show them?
5. **Bridge default** — When a switch stops the Bridge default, should Bridge wait, ask the user, or request a switch back?
6. **Native engines** — Which engines run natively on each OS, and who supplies their executables?
