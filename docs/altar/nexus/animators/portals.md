---
title: Portals
description: Nexus design for remote model providers. Covers the Portal list, the Inspector for a selected Portal, how a key is referenced by name and never shown, the direct and proxy routes, the notice that requests leave the machine, checking a connection, adding and editing a Portal, what saving needs, other states such as a missing or rejected key or an unreachable proxy, and open questions.
icon: material/cloud-arrow-up-outline
---

# :material-cloud-arrow-up-outline: Portals

> _What crosses the rift leaves the keep._

!!! summary "Introduction"
    A Portal calls a model at a remote provider, such as OpenAI or Google. LychD can reach it but cannot start, stop, or repair it, and every request to it leaves the machine. The Portals view shows each provider, how its key is held, and whether it answers.

!!! note "Design draft"
    The mockups show the planned view. Labels and saving rules shared with Soulstones are defined in [Animators](index.md). See [Current API](index.md#current-api) for what exists now.

## Purpose

The operator opens Portals to:

- connect a provider and choose whether Vessel or the proxy holds its key
- check that a key works after it was stored or replaced on the host
- see which providers can receive data from this machine
- find out why a Portal fails

From Portals, the operator goes to the [security status](../index.md#security-status) for credential warnings, to [Bridge](../../bridge/index.md) once a Portal is **Ready**, or to [Soulstones](soulstones.md) to keep the work on this machine.

## Portal list

![Portals list with openai-main Ready through the proxy, gemini Direct and Not checked, and openrouter Failed with a missing key, below a notice that Portals send data off this machine](../../../assets/altar/nexus/portals-list.png)

From top to bottom, the view shows:

1. **Header** — when Nexus captured the snapshot, the Codex mode, and **Proxy** as **Running**, **Unreachable**, or **Not configured**.
2. **Egress notice** — a request to a Portal carries its prompt, file excerpts, and tool results to the provider, and LychD does not limit provider charges. The notice links to the Overview.
3. **Remote providers** — one row per Portal, sorted by name, and **Add Portal**.

| Column | Content |
| --- | --- |
| Portal | The name, the **Default** badge, the provider, and the endpoint host. |
| Route | **Direct** or **Through proxy**, and who holds the key. |
| Key | **Present**, **Missing**, or **None** when the provider needs no key. |
| Readiness | The [readiness label](index.md#readiness) and, when needed, the [configuration status](index.md#configuration-status). |
| Checked | The time of the last check, or a dash when none has run. |

## Selected Portal

![Inspector for gemini showing that no check has run, its endpoint and direct route, the key name and who can read it, and what leaves the machine](../../../assets/altar/nexus/portals-selected.png)

From top to bottom, the Inspector shows:

1. **Identity** — the name, the Rune path, the readiness and configuration chips, the route, and **Default**.
2. **What it serves** — the models the provider listed for this key at the last check, and whether Bridge uses the Portal by default. Without a check, it says that no list is available.
3. **Route** — the provider, the endpoint, and **Direct from Vessel** or **Through proxy**.
4. **Key** — the secret's name, **Present** or **Missing**, and who can read it. Never the value.
5. **What leaves this machine** — the provider that receives requests, and the fact that LychD does not enforce a spending limit.
6. **Actions** — **Check connection**, **Edit**, **Make default**, and **Remove**.

## Keys and routes

| Route | Who holds the key | Who can read it |
| --- | --- | --- |
| **Direct** (default) | Vessel | Vessel and any code loaded into it. Untrusted jobs run in a separate process that cannot read it. |
| **Through proxy** | The proxy | Only the proxy. Vessel and its jobs call the proxy's route for this provider. |

Direct access is the default for a trusted Vessel that isolates untrusted jobs. The proxy keeps the key away from a Vessel that must not read it. [Credential access](../../../covenants/09-security.md#credential-access) · [Proxy](../../../covenants/40-proxy.md#decision)

Nexus never asks for, stores, or shows a key value. The Rune holds only the secret's name. The operator stores and replaces the key on the host, then uses **Check connection**. [Protected installation](../../../covenants/13-layout.md#protected-installation)

If the proxy or its key is unavailable, a call through the proxy fails. It never falls back to the direct route.

## Checking a connection

**Check connection** sends one request through the configured route to list the provider's models. The request carries no prompt or file content, but it does reach the provider and use the key.

| Result | Readiness |
| --- | --- |
| The provider lists models | **Ready**, with the models under **What it serves** |
| The provider rejects the key | **Failed**, with the reason **key rejected** |
| The endpoint or the proxy does not answer | **Unreachable** |
| The key is missing | **Failed**, with the reason **key missing**. Nexus sends nothing. |

Nexus checks a Portal only when the operator asks or when a run calls it. No background traffic reaches a provider.

## Adding and editing

![Add a Portal dialog for mistral with its endpoint, the key name stored on the host, the proxy route selected, and a preview that requests will leave the machine](../../../assets/altar/nexus/portals-add.png)

**Add Portal** and **Edit** open the same form.

| Field | Content |
| --- | --- |
| Name | Unique across Soulstones and Portals. It stays fixed after adding. |
| Provider | Chosen from the providers LychD supports. It fills in the endpoint. |
| Endpoint | Changed only for a compatible endpoint. |
| Key name | The name of the secret on the host. The key shows as **Missing** until the secret exists. |
| Route | **Through proxy** or **Direct**. |

**After this change** names the host that will receive requests, states that no run uses the Portal until it is **Ready** and selected, and says whether the change will be staged or saved.

Nexus disables the save button and explains a refusal next to the field:

| Request | Explanation shown |
| --- | --- |
| Name already used | Names are unique across Soulstones and Portals. The message links to the existing Animator. |
| Credentials in the endpoint | Keys belong in a secret on the host, not in the URL. |
| Plain HTTP to another host | Requests would cross the network unencrypted. |
| Through proxy without a proxy | The deployment has no proxy. Choose **Direct** or configure the proxy on the host. |

## Saving

Rune edits follow [Saving](index.md#saving). For a Portal:

- A new Portal, endpoint, or route changes where data can go. In locked mode, the Updater shows the endpoint and route in the diff before the operator applies it.
- **Through proxy** also needs a proxy grant for this provider. The host approves it with the draft.
- Replacing the key changes no Rune. The operator replaces the secret on the host and then checks the connection.
- Removing a Portal stops new requests once the change is active. Requests already sent stay with the provider.

## Other states

| State | What Portals shows |
| --- | --- |
| No Portals | **No Portal yet. Work stays on this machine.**, with **Add Portal**. The egress notice is hidden. |
| Key missing | **Missing** in the Key column and **Failed** in Readiness. The Inspector names the secret to store. |
| Key rejected | **Failed** with the reason from the provider. |
| Proxy unreachable | **Proxy Unreachable** in the header. Portals that use the proxy show **Unreachable**. Direct Portals are unaffected. |
| Proxy not configured | **Through proxy** is disabled in the form. |
| Refresh failed | The header keeps the last capture time and adds **Could not refresh**. |

## Additions to the earlier mockups

The earlier Nexus mockups listed a Portal as a read-only row with an unknown state. These additions let the operator manage it without seeing a key:

- **Route and Key columns** show who holds each key and whether it exists, without its value.
- **The egress notice** says plainly that requests leave the machine and that spending is not capped.
- **Check connection** turns **Not checked** into a real result when the operator asks for one.
- **Proxy status in the header** explains why every proxy Portal is **Unreachable** at once.
- **The route choice when adding** puts the decision about key custody in front of the operator.

## Open questions

1. **Model list** — Should a Portal Rune list the models it may use, so that new models from a provider are not used without review?
2. **Spending** — Should LychD track or cap provider spending for each Portal?
3. **Approval** — Should adding a Portal or changing its endpoint need host approval even when the Codex is writable, as [Paths](../sandbox/paths.md) asks for wider folder access?
4. **Data rules** — Should a run ask before it sends file excerpts to a Portal, and should some folders never leave the machine?
5. **Background checks** — Should Nexus check Portals on a schedule, given that every check reaches the provider?
6. **Key rotation** — Does a direct Portal need Vessel to restart before it reads a replaced secret?
