---
title: Summoning
icon: material/fire
description: Detailed recipe how to install and init the lich.
---

# :material-fire: Summoning

> _Inscribe, bind, then wake._

!!! summary "Introduction"
    The Magus prepares a LychD host from a regular user account. This page records each command in the order the setup runs it.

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
