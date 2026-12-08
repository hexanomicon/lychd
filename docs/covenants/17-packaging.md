---
title: Packaging
description: Installer responsibilities for registering services and the outstanding decisions about removing a deployment.
icon: material/package-variant-closed
---

# :material-package-variant-closed: Packaging

> _Leave the operator’s work in their hands._

!!! summary "Introduction"
    Removing a deployment involves two separate choices. The installer must know which service definitions it owns. The operator also needs to know what happens to the workspace, database, and credentials.

## Requirements

The installer must identify the services it registered and the [protected files](13-layout.md#protected-installation) it installed.

## Decision

Use the platform registration adapter described in [Services](08-services.md#integration). Data retention on uninstall is a product decision shared across platforms. Each platform adapter handles the OS-specific registrations and paths.

## Open questions

Which files and volumes should uninstall retain by default, and how should the operator explicitly request their removal?
