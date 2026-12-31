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

1. **Stable names** — a Rune or workspace has the same relative path on every host.
2. **Separate lifetimes** — clearing the cache must preserve configuration, work, and database contents.
3. **Protected installation** — Vessel may edit the source mirror. The host controls the installed Reactor, Updater, and administrative CLI under the [Security decision](09-security.md).

## Decision

### User directories

Keeping rebuildable artifacts under a separate cache root satisfies R2. The table shows the default roots returned by the resolver for the current user. Windows uses the user's roaming and local AppData locations. For a machine service, the installer records which deployment directories it serves.

| Root | Linux | macOS | Windows |
| --- | --- | --- | --- |
| Configuration (Codex) | `~/.config/lychd` | `~/Library/Application Support/lychd` | `%APPDATA%\lychd` |
| Local data (Crypt) | `~/.local/share/lychd` | `~/Library/Application Support/lychd` | `%LOCALAPPDATA%\lychd` |
| Cache | `~/.cache/lychd` | `~/Library/Caches/lychd` | `%LOCALAPPDATA%\lychd\Cache` |

`platformdirs` resolves these locations. On Linux and macOS, an absolute `XDG_CONFIG_HOME`, `XDG_DATA_HOME` or `XDG_CACHE_HOME` replaces the default. On macOS, Codex and Crypt share an Application Support directory by default. On Windows, the database and workspace stay local even when the user’s settings roam. [XDG base directories](https://specifications.freedesktop.org/basedir/latest/) · [Apple Library directories](https://developer.apple.com/library/archive/documentation/FileManagement/Conceptual/FileSystemProgrammingGuide/MacOSXDirectories/MacOSXDirectories.html) · [Windows known folders](https://learn.microsoft.com/en-us/windows/win32/shell/knownfolderid)

### Shared layout

The resolver locates `lychd.toml` and `runes/` under Codex. The table gives the planned paths for other components.

| Under | Relative paths | Use |
| --- | --- | --- |
| Codex | `runes/animators/soulstones/`, `runes/animators/portals/` | Local and remote Animator definitions |
| Codex | `runes/access/users/`, `runes/access/sigils/` | User and Sigil definitions |
| Crypt | `lab/`, `core/`, `compositions/` | Working files, editable source mirror, installed Compositions |
| Crypt | `reactor/policy.toml` | The operator's [approvals](../sepulcher/extensions/runes.md#approvals) for bind, which no container can change |
| Crypt | `postgres/data/` | Host folder bind-mounted as the data directory of the LychD-managed PostgreSQL container |
| Crypt | `postgres/snapshots/` | Database snapshots, kept on the same filesystem as `postgres/data/` |
| Cache | The cache root itself | Rebuildable artifacts |

Changing how Vessel runs can reuse the same workspace and database endpoint. Moving PostgreSQL itself can reuse its data directory if the old server has stopped, the new server can access the complete cluster, and its version and storage format are compatible. For example, a server on another machine may need a [backup and restore](07-snapshots.md#decision) to move data out of a volume inside Podman Machine.

For R1, `lychd.system.constants` defines shared relative paths as `PATH_*` constants typed `Final[Path]`. Derive child paths from their parents, such as `PATH_RUNES_DIR`. `get_paths()` resolves the user’s roots at call time and returns a `SystemRoots` instance that also provides the settings file and runes directory paths.

`lychd.system.layout.LAYOUT` lists the managed folders. Each entry names its root, relative path and uninstall scope. [`lychd status`](../summoning.md#checking-the-folders) compares the list with the disk.

`LayoutService`, install and uninstall access the disk through the `Filesystem` interface in `lychd.system.layout.filesystems`. `default_filesystem()` picks the adapter for the platform. The generic adapter creates regular directories, and the Linux adapter adds mounts, filesystem types and Btrfs subvolumes. Support for another platform’s storage needs a new adapter.

### Protected installation

A deployment can keep its private and shared files under one host directory.

```text
lychd/           # host controls the directory entries
├── reactor/     # installed Reactor and its dependencies
├── credentials/ # operator-managed credential files
└── shared/      # content made available to Vessel
```

For R3, the default deployment gives Vessel read-only access to the active `lychd.toml` and `runes/` and protects their parent directories against replacement. In optional writable mode, Vessel can write the Codex it consumes. Keep `shared/` writable where Vessel needs it. [Configuration modes](12-configuration.md#configuration-modes)

The administrative CLI and Updater belong to the host’s protected installation in both modes. Protect their entry points, the code and dependencies they load, and the parent directories that control replacement. The editable `core/` mirror is a workspace for proposing code changes. Installed administrative commands load their code from the protected installation. [Administrative CLI](19-cli.md#administrative-commands) · [Release approval](25-hitl.md#installing-releases)

Use a private `credentials/` directory outside the shared tree by default. Configuration refers to a credential by name. The operator can also bind that name to an existing file at an explicit host path. Each service receives only the credentials it uses. See [Credential access](09-security.md#credential-access).

Vessel prepares locked-mode configuration drafts under `shared/`. The host transfers the candidate under review into protected storage before approval. [Applying a staged edit](12-configuration.md#applying-a-staged-edit)
