---
title: Reactor
description: Reactor's host authority, Vessel startup, PostgreSQL readiness, and how Reactor switches Soulstone Animators that share a GPU.
icon: material/swap-horizontal
---

# :material-swap-horizontal: Reactor

> _The keeper wakes before the Vessel._

!!! summary "Introduction"
    Reactor is the planned host service that stays up while Vessel stops or is replaced. It manages the [deployment’s containers](../covenants/08-services.md#decision) and authorizes [host jobs](../covenants/10-privilege.md#host-jobs).

## Host authority

Vessel requests an operation by an approved service or job ID. Reactor authenticates the caller, checks the grant for that operation and target, and reads launch details from the protected deployment. The host protects installed Reactor code, service definitions, and grants in both Codex modes. [Host operations](../covenants/10-privilege.md#decision) · [Configuration modes](../covenants/12-configuration.md#configuration-modes)

Vessel can prepare Reactor changes in its writable source mirror. The operator approves a specific release and has it installed through the host’s protected release workflow. The service manager runs that installed copy. [Protected installation](../covenants/13-layout.md#protected-installation) · [Installing releases](../covenants/25-hitl.md#installing-releases)

## Starting Vessel

Reactor either starts Vessel immediately or waits for the local operator to request it through the LychD CLI. If Reactor autostart is disabled, the CLI first asks the host service manager to start Reactor.

For managed PostgreSQL, Reactor starts the database if needed and waits until it accepts connections before it starts Vessel. For an external database, the operator handles startup and Vessel connects to the configured URL.

## Switching Soulstones

When two Soulstone containers need the same GPU and cannot run together, Reactor handles one switch at a time for that GPU. Independently managed [Portals](../covenants/08-services.md#model-servers) stay outside the switch.

1. Pause new work on the outgoing Animator and let active work finish. If the timeout expires, resume accepting work and report the Animator as busy. Only a [separately authorized force request](../covenants/10-privilege.md#model-activation) can interrupt active work.
2. Stop the running Animator and confirm it has released the shared resources.
3. Start the requested container from its approved service definition. The container runtime must expose the required GPU to the inference backend.
4. Check that the model is ready to serve before reporting success.

Where the service manager enforces conflict and stop order, Reactor can delegate the replacement after active work finishes. Reactor still checks that the new model is ready.

A restart policy must respect an intentional stop, or the old model can reclaim the GPU. If Reactor itself restarts during a switch, it checks which engines are still running before starting a conflicting model.

If the replacement fails to start or become ready, Reactor reports the error and the observed state of both engines. The orchestrator can use that result to choose another Animator. Reactor leaves the stopped model offline.

See [Differences](../deployments/platform-differences.md) for platform registration and logs.
