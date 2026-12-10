---
title: Summoning
icon: material/fire
description: Detailed recipe how to install and init the lich.
---

# :material-fire: Summoning

> _Inscribe, bind, then wake._

!!! summary "Introduction"
    The Magus prepares a LychD host from a regular user account. This page records each command in the order the setup runs it.

## Binding the Runes

After editing `lychd.toml` or a Rune, the Magus generates the service definitions for the managed containers. [Runes](sepulcher/extensions/runes.md#binding) describes what bind generates.

```sh
lychd config-path   # locate lychd.toml; the runes/ directory sits beside it
lychd bind          # validate everything, then write the Quadlets
```

By default, bind replaces `assembly/quadlet/` under the [cache directory](covenants/13-layout.md#user-directories), such as `~/.cache/lychd/assembly/quadlet/` on Linux. `--output DIR` selects another directory. Bind replaces only an empty directory or one it created earlier, so pointing it at a directory of hand-written units fails without changing anything.

To check the generated units without installing them, run Podman's generator in dry-run mode. Its path depends on the distribution, such as `/usr/libexec/podman/quadlet` on Fedora:

```sh
QUADLET_UNIT_DIRS=~/.cache/lychd/assembly/quadlet /usr/lib/podman/quadlet -dryrun -user
```

On a failure, bind prints `Nothing was generated.` followed by every problem, each naming the file and setting. The previous output stays in place. After fixing the files, the Magus runs bind again.
