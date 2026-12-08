---
title: Layout
description: Where LychD keeps configuration, credentials, data, and cache on each OS, and which paths Vessel may access.
icon: material/file-tree
---

# :material-file-tree: Layout

> _A place for each rune._

!!! summary "Introduction"
    Operators need to find their configuration, workspace, and database on each host. Reactor also needs an installed copy it can trust when Vessel has write access to the workspace.

## Requirements

- **Stable names** — a Rune or workspace has the same relative path on every host.
- **Separate lifetimes** — clearing the cache must preserve configuration, work, and database contents.
- **Protected installation** — Vessel may edit the source mirror. Changes to the running Reactor and ReactorUpdater follow the [Security decision](09-security.md).

## Decision

### User directories

These are the default roots returned by the resolver for the current user. Linux honors absolute XDG overrides. Windows uses the user's roaming and local AppData locations. For a machine service, the installer records which deployment directories it serves.

| Root | Linux | macOS | Windows |
| --- | --- | --- | --- |
| Configuration (Codex) | `~/.config/lychd` | `~/Library/Application Support/lychd` | `%APPDATA%\lychd` |
| Local data (Crypt) | `~/.local/share/lychd` | `~/Library/Application Support/lychd` | `%LOCALAPPDATA%\lychd` |
| Cache | `~/.cache/lychd` | `~/Library/Caches/lychd` | `%LOCALAPPDATA%\lychd\Cache` |

On macOS, Codex and Crypt share an Application Support directory. On Windows, the database and workspace stay local even when the user’s settings roam. [XDG base directories](https://specifications.freedesktop.org/basedir/latest/) · [Apple Library directories](https://developer.apple.com/library/archive/documentation/FileManagement/Conceptual/FileSystemProgrammingGuide/MacOSXDirectories/MacOSXDirectories.html) · [Windows known folders](https://learn.microsoft.com/en-us/windows/win32/shell/knownfolderid)

### Shared layout

The resolver locates `lychd.toml` and `runes/` under Codex. The table gives the planned paths for other components.

| Under | Relative paths | Use |
| --- | --- | --- |
| Codex | `runes/animator/soulstones/`, `runes/animator/portals/` | Local and remote Animator definitions |
| Crypt | `lab/`, `core/`, `extensions/` | Working files, editable source mirror, installed extensions |
| Crypt | `postgres/data/` | Database files for a LychD-managed native PostgreSQL instance |
| Cache | `assembly/` | Rebuildable artifacts |

Changing how Vessel runs can reuse the same workspace and database endpoint. Moving PostgreSQL itself can reuse its data directory if the old server has stopped, the new server can access the complete cluster, and its version and storage format are compatible. For example, a native server may need a [backup and restore](07-snapshots.md#decision) to move data out of a volume inside Podman Machine.

As components are added, define their fixed relative paths in `lychd.system.constants` as `PATH_*` constants typed `Final[Path]`. Derive child paths from their parents and reuse existing names such as `RUNES_DIRNAME`. Platform modules supply the OS defaults. `lychd.system.paths.get_paths()` resolves the user’s home and environment at call time.

### Protected installation

A deployment can keep its private and shared files under one host directory.

```text
lychd/           # host controls the directory entries
├── reactor/     # Reactor, ReactorUpdater, and their dependencies
├── credentials/ # operator-managed credential files
└── shared/      # content made available to Vessel
```

Give a containerized Vessel write access only to the shared directories it needs. Mount the active `lychd.toml` and `runes/` read-only where Vessel needs them. For a native Vessel, enforce equivalent permissions under a separate identity or sandbox. Protect the parent directories too so Vessel cannot replace the active configuration or `reactor/` by renaming them.

Use a private `credentials/` directory outside the shared tree by default. Configuration refers to a credential by name. The operator can also bind that name to an existing file at an explicit host path. Each service receives only the credentials it uses. See [Credential access](09-security.md#credential-access).

Vessel prepares configuration proposals under `shared/` and code changes in its editable `core/` mirror. ReactorUpdater installs [approved revisions](25-hitl.md#decision) in the active Codex or protected release.
