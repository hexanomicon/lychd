---
title: Packaging
description: How the installer identifies its services and files, and what removing a deployment deletes by default.
icon: material/package-variant-closed
---

# :material-package-variant-closed: Packaging

> _Leave the operator’s work in their hands._

!!! summary "Introduction"
    Removing a deployment involves two separate choices. The installer must know which service definitions it owns. The operator also needs to know what happens to the workspace, database, and credentials.

## Requirements

1. **Installation ownership** — the installer must identify the services it registered and the [protected files](13-layout.md#protected-installation) it installed.

## Decision

The [platform registration adapter](08-services.md#integration) handles the OS-specific registrations and paths. Service IDs cover the registration part of R1.

The [declared layout](13-layout.md#shared-layout) identifies the managed files. Uninstall checks the paths on disk instead of a record of what install created, so a database restored by the operator still belongs to the deployment.

By default, uninstall removes the managed installation, including the database and configuration, and keeps the operator’s working files in `lab/`. [Uninstalling](../summoning.md#uninstalling) lists the flags and safety checks.
