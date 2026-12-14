---
title: Animators
description: Nexus design for the models LychD can use. Covers what Soulstones (local model engines) and Portals (remote providers) share and where they differ, the readiness and configuration labels both views use, what Animators add to the Nexus Overview, the difference between editing a Rune and switching a running Soulstone, what saving does, who sees a change and when, and the Rune schema that exists today.
icon: material/lightning-bolt-outline
---

# :material-lightning-bolt-outline: Animators

> _No spark answers until it is bound and named._

!!! summary "Introduction"
    An Animator is a source of model work that LychD can call. A [Soulstone](soulstones.md) runs a model on this machine, and LychD can start, stop, and switch it. A [Portal](portals.md) calls a model at a remote provider, which LychD can reach but not control. Nexus shows the two kinds in separate views that share the readiness labels and saving rules described here.

!!! note "Design draft"
    The mockups show the planned views. Today LychD defines the Animator Rune schemas but loads no Rune and serves no Animator endpoint. See [Current API](#current-api) for what exists now.

## Purpose

The operator opens Animators to:

- see which models can answer now and which one Bridge uses by default
- switch which local model holds the GPU
- add a model on this machine or connect a remote provider
- find out why a model does not answer
- check which providers can receive data from this machine and how their keys are held

The operator reaches Animators from the **Inference** row of the [Overview](../index.md#capabilities-inspector) or from the Nexus sidebar. From a Soulstone, the operator goes to [Paths](../sandbox/paths.md) for the models folder, to [Bridge](../../bridge/index.md) to use a model, or to [Orb](../../orb/index.md) for a run that waits on a switch. From a Portal, the operator goes to the [security status](../index.md#security-status) for credential warnings.

## Soulstones and Portals

Each Animator is declared in one Rune under the Codex, in `runes/animator/soulstones/` or `runes/animator/portals/`. [Shared layout](../../../covenants/13-layout.md#shared-layout)

| | Soulstone | Portal |
| --- | --- | --- |
| Where the model runs | On this machine, natively or in a container | At the provider |
| Who starts and stops it | Reactor, when Vessel or the operator requests it | The provider. LychD cannot start, stop, or repair it. |
| What it needs | A model file, a free loopback port, and often a GPU | An endpoint and a key stored on the host |
| What leaves the machine | Nothing | Every request, including its prompt, file excerpts, and tool results |
| Cost | Local hardware and power | Provider charges, which LychD does not limit |
| Change at runtime | A switch starts one Soulstone and can stop another | None. Only Rune edits. |

Every Animator has a `name`, a `description`, and a `base_url`. The name uses lowercase letters, digits, and single hyphens, and is unique across Soulstones and Portals.

Both views follow the same layout:

1. **Header** — when Nexus captured the snapshot, the Codex mode (**Locked** or **Writable**), and the host service the view depends on: Reactor for Soulstones, the proxy for Portals.
2. **List** — one row per Animator, not per model. The operator edits one Rune per Animator, Reactor switches by Soulstone ID, and a key belongs to one Portal. The second line of a row names the model file or the provider.
3. **Inspector** — opens in the right panel when the operator selects a row. Selecting a row changes nothing. Keyboard and narrow-window behavior follow [Paths](../sandbox/paths.md).

A **Default** badge marks the Animator that Bridge uses when a conversation names none.

## Readiness

Readiness says whether an Animator answers now. Each label appears as text beside its color, and the time of the check stays next to it.

| Label | Soulstone | Portal |
| --- | --- | --- |
| **Ready** | The model answered its last check. | The provider answered its last check through the configured route. |
| **Starting** | Reactor started it and the model is loading. | Not used |
| **Not loaded** | The engine runs, but this model is not loaded. | Not used |
| **Stopping** | A switch is draining or stopping it. | Not used |
| **Stopped** | It does not run. | Not used |
| **Unreachable** | Not used | The endpoint or the proxy does not answer. |
| **Failed** | Starting or checking failed. The Inspector gives the reason. | The check failed, for example because the provider rejected the key. |
| **Unknown** | No recent check. | Not used |
| **Not checked** | Not used | No check has run. A Portal is never Ready only because its Rune exists. |

A check that is no longer fresh shows as **Unknown · last Ready 10:31**. Nexus never shows an unknown state as Stopped, because a model that may still run and one that is known to be down need different action.

### Configuration status

A second chip appears when the Rune is not simply active. It uses the words of [Paths](../sandbox/paths.md):

| Status | Meaning |
| --- | --- |
| **Staged** | The change is in the locked-mode draft and is not active yet. |
| **Restart required** | Writable mode saved the change to the Codex. Vessel applies it at its next start. |
| **Awaiting host** | The Rune changed, but the host still runs the previously approved service definition. |
| **Out of date** | The host refused the draft because the active Codex changed after it was staged. |
| **Missing** | The Rune refers to a model file or a secret that does not exist. |
| **Unavailable** | This host has no launcher for the requested placement. [Execution](../sandbox/execution.md) |

Readiness and configuration status stay separate, so a Soulstone can be **Ready** with a **Staged** change. A dot beside Soulstones or Portals in the sidebar marks an Animator that is **Failed**, is **Missing** something, or raises a security warning.

## Overview summary

The **Inference** row in the Overview Inspector shows the number of Soulstones and Portals, the default Animator and its readiness, and the most serious state among the others. With no Animator, it reads **No Animator configured** and links to **Add Soulstone**. A new installation starts in this state, and Bridge cannot answer until it changes.

Protections belong in the [security status](../index.md#security-status), with the detail next to the affected setting:

| Area | What Animators add |
| --- | --- |
| Credentials | Each Portal key with its consumer and route, without its value. A direct Portal whose key untrusted jobs could read is a warning. [Credential access](../../../covenants/09-security.md#credential-access) |
| Network | A warning for a Soulstone port published beyond loopback. [Network access](../../../covenants/09-security.md#network-access) |
| Host installation | A warning for a Soulstone image that is not pinned by digest. [Deployment definitions](../../../covenants/08-services.md#deployment-definitions) |
| Egress | A notice with the number of Portals that can receive data from this machine. |

A missing model file or key stops one Animator but weakens no protection, so it stays in the Inspector and the sidebar dot.

## Two kinds of change

| | Editing a Rune | Switching a Soulstone |
| --- | --- | --- |
| Applies to | Soulstones and Portals | Soulstones |
| What changes | The Animator's configuration in the Codex | Which Soulstone runs. No setting changes. |
| Path | Saved or staged by [Codex mode](../../../covenants/12-configuration.md#configuration-modes). A new service definition also needs host approval. | Vessel asks Reactor, which acts within the approved definition. [Model activation](../../../covenants/10-privilege.md#model-activation) |
| Takes effect | At Vessel's next start, or when the host installs the new service definition | During the switch, after active work drains |
| Details | [Saving](#saving), [Editing a Soulstone](soulstones.md#adding-and-editing), [Editing a Portal](portals.md#adding-and-editing) | [Switching](soulstones.md#switching) |

## Saving

| Codex mode | What saving does | What the operator sees |
| --- | --- | --- |
| **Locked** (default) | Vessel adds the new or changed Rune to the deployment's draft under `shared/`. The active Codex stays the same. | **Staged**, and a banner that counts the staged changes. |
| **Writable** | Vessel validates the Rune and writes it to the Codex. | **Restart required** until Vessel loads it. A Soulstone launch change shows **Awaiting host** until the host installs its new service definition. |

In locked mode, the operator applies the draft on the host with the [Updater](../../../covenants/12-configuration.md#applying-a-staged-edit), which shows the diff and installs all staged changes together. A Soulstone's service definition comes from an operator-approved copy of its Rune, so a launch change needs host approval in both modes. [Deployment definitions](../../../covenants/08-services.md#deployment-definitions)

Nexus checks a form as the operator fills it in, and Vessel checks the Rune again when it saves. Removing an Animator follows the same path as an edit.

### Who sees a change

| Who | After a Rune edit | During a Soulstone switch |
| --- | --- | --- |
| The operator who acted | Immediately, as **Staged**, **Restart required**, or **Awaiting host** | Immediately, as a progress banner |
| Other operators with Nexus access | At their next refresh. All operators share one draft per deployment. | At their next refresh, as the same banner. A second switch on the same GPU waits. |
| Vessel | At its next start with the applied Codex | At once. New work goes to the incoming Soulstone once it is **Ready**. |
| Reactor and the service manager | When the host installs the new service definition | Throughout the switch |
| Bridge users | When the Animator is **Ready** after the change | Replies in progress finish. New messages wait until a chat model is **Ready**. |
| Running jobs and runs | They keep the active configuration until Vessel restarts. | Work on the outgoing Soulstone drains first. A run that needs it waits. |

## Additions to the earlier mockups

The earlier Nexus mockups listed **Capabilities** and **Transitions** under Operations, and the Overview Inspector summarized inference as **Ready**. These additions make the views follow what the operator edits and what the host does:

- **Animators group** — Soulstones and Portals replace the model rows of Capabilities. Under A2A, Capabilities now describes what the instance offers to peers.
- **Switches in place** — a switch appears where it starts, in the Soulstones banner and the Inspector, instead of a separate Transitions view.
- **One row per Animator** — matches the Rune the operator edits and the ID Reactor switches.
- **Separate chips** — a staged edit cannot hide whether a model answers.
- **Unknown stays Unknown** — an old check never reads as a working model.
- **No Animator configured** — a new installation gets a next step instead of an empty summary.
- **Default badge** — shows which Animator Bridge depends on before a switch stops it.

## Open questions

1. **Default** — Where does the Bridge default live: a Codex setting, an operator preference, or each conversation? Can a Portal be the default?
2. **Freshness** — How often does Nexus check readiness, and when does a check stop counting as fresh?
3. **Change history** — Should one Nexus history list staged drafts and switches together, or does each view keep its own?
4. **Who may edit** — Which [Sigil](../Sigils.md) grants viewing, editing a Rune, and requesting a switch?
5. **Naming** — The Overview Inspector is titled Capabilities while A2A also has Capabilities. Should the Overview rename its panel?

## Current API

??? info "What works today"
    Vessel serves no Animator endpoint, and nothing loads Rune files yet. The Rune schemas exist:

    ```python
    --8<-- "src/backend/lychd/config/runes/animation.py"
    ```

    Validation refuses unknown fields and reserves each host port once across the server and all Soulstone Runes. `[lychd].models_dir`, with the default `~/models`, and `[lychd].default_soulstone_mounts`, which mounts it read-only at `/models`, are defined but not used yet.
