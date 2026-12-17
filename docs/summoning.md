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

After editing `lychd.toml` or a Rune, the Magus registers the managed containers as services. [Runes](sepulcher/extensions/runes.md#binding) describes what bind generates and how it recovers from a failure.

```sh
lychd config-path      # locate lychd.toml; the runes/ directory sits beside it
lychd bind --dry-run   # validate everything and show the plan
lychd bind             # register the services with the systemd user manager
lychd unbind           # stop and unregister them again
```

Bind runs as the regular user and starts nothing. It refuses to run while LychD services are running. `lychd bind --force-stop` stops them first. On Linux, it replaces only `~/.config/containers/systemd/lychd/`. To inspect the units Podman generates, run `systemctl --user cat lychd-vessel.service`.

If the configuration is invalid, bind prints `Nothing was changed.` followed by every problem, each naming the file and setting. The registered services stay as they were. After fixing the files, the Magus runs bind again.
