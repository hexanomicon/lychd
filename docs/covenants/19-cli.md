---
title: CLI
description: Which commands need the server, how command output works in a pipeline, and where operators run administrative commands.
icon: material/console-line
---

# :material-console-line: CLI

> _Leave stdout to the command._

!!! summary "Introduction"
    An operator may need to locate the configuration before starting Vessel. Commands that apply protected changes use the host's administrative authority.

## Requirements

1. **Base installation** — help and configuration discovery must work with the base Python package.
2. **Pipelines** — scripts must be able to read a command's result while diagnostics are enabled.
3. **Administrative authority** — the host controls the administrative CLI, its executable and imports, its dependencies, and the parent directories that protect them from replacement. The operator authorizes each protected operation within its own scope.

## Decision

Click exposes the local commands through `lychd`. Litestar reuses them and adds commands that need the server application, including [worker diagnostics](14-workers.md#decision) (R1).

Standalone commands write results to stdout. Diagnostics go to stderr, so piping the result leaves terminal logs readable (R2).

### Administrative commands

For R3, the operator runs Updater commands from the [protected host installation](13-layout.md#protected-installation). Help and configuration discovery run with ordinary user permissions. The administrative command runs with the host permissions required for the selected operation, using executable code and imports from the protected installation. The editable source mirror supplies proposal inputs.

The first planned Updater command [applies a staged configuration edit](12-configuration.md#applying-a-staged-edit). Installing a protected release uses separate authorization. The host administrator or package manager maintains the Updater installation. [Approval and activation](25-hitl.md#decision)
