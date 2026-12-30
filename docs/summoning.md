---
title: Summoning
icon: material/fire
description: Detailed recipe how to install and init the lich.
---

# :material-fire: Summoning

> _Inscribe, bind, then wake._

!!! summary "Introduction"
    The Magus prepares a LychD host from a regular user account. This page records each command in the order the setup runs it.

## Installing

`lychd install` creates the [installation folders](covenants/13-layout.md#shared-layout) and the [starter files](sepulcher/extensions/runes.md#starter-files). New folders are private to the Magus. Existing files, folders and permissions stay as they are, so the command is safe to run again.

The command refuses to run as root. If a folder needs administrator privileges, install finishes the other steps, explains the reason, writes a script and exits with 1. LychD never runs the script. After reviewing it and running it with `sudo sh`, the Magus runs `lychd install` again as the same user.

On Btrfs, a new `postgres/data/` becomes a subvolume, which PostgreSQL snapshots need. This requires the `btrfs` command from `btrfs-progs`. On other filesystems, install creates a regular directory and prints a hint. It never converts an existing database.

## Checking the folders

`lychd status` compares the [installation folders](covenants/13-layout.md#shared-layout) with the disk and changes nothing. Each folder is `present`, `missing` or `blocked`. A blocked folder has something else in its place, such as a file or a symlink, and the reason follows the label.

The last line names the filesystem that holds the database and whether it supports snapshots. An existing database in a regular Btrfs directory does not, because snapshots need a subvolume.

The command exits with 1 when a folder is blocked. Setting `NO_COLOR` turns colors off.

## Binding the Runes

After editing `lychd.toml` or a Rune in the [Codex](covenants/13-layout.md#user-directories), the Magus registers the managed containers as services. [Runes](sepulcher/extensions/runes.md#binding) describes what bind generates and how it recovers from a failure.

```sh
lychd bind --dry-run   # validate everything and show the plan
lychd bind             # register the services with the systemd user manager
lychd unbind           # stop and unregister them again
```

Bind runs as the regular user and starts nothing. It refuses to run while LychD services are running. `lychd bind --force-stop` stops them first. On Linux, it replaces only `~/.config/containers/systemd/lychd/`. To inspect the units Podman generates, run `systemctl --user cat lychd-vessel.service`.

If the configuration is invalid, bind prints `Nothing was changed.` followed by every problem, each naming the file and setting. The registered services stay as they were. After fixing the files, the Magus runs bind again.

## Uninstalling

!!! warning "Default removal"
    `lychd uninstall` deletes the local database, its snapshots and the configuration unless a flag keeps them.

The command refuses to run while LychD services are running, even if their Quadlet files are gone. It lists every path with its file count and estimated size, asks for confirmation, unregisters the services and then deletes the files. If the services cannot be unregistered, no files are deleted.

| Flag | Effect |
| --- | --- |
| `--keep-database`, `--keep-snapshots` | Keep the PostgreSQL data or its snapshots |
| `--keep-config` | Keep `lychd.toml`, the Runes and the bind approvals in `reactor/policy.toml` |
| `--keep-cache`, `--keep-compositions`, `--keep-core` | Keep the named folder |
| `--delete-lab` | Also delete the working files in `lab/`, which stay by default |
| `--yes` | Skip the confirmation, but no safety check |

Podman secrets and images, external databases and files that LychD does not manage always stay. The Codex, Crypt and cache roots are removed only when empty.

Uninstall refuses a managed folder that is a symlink, contains a mount or contains an unexpected Btrfs subvolume. If files belong to another user, it writes a script that hands them over to the Magus. The next run then checks and deletes them.

A clean reinstall is `lychd uninstall && lychd install`, or `lychd uninstall --yes && lychd install` for unattended use. Uninstall exits with a nonzero code if it is cancelled, fails or leaves an administrator step, so install does not start.
