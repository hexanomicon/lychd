---
title: Summoning
icon: material/fire
description: Detailed recipe how to install and init the lich.
---

# :material-fire: Summoning

## Check the installation

`lychd status` shows every folder LychD installs for the current user and changes nothing on disk.

```text
$ lychd status
~/.config/lychd
└── runes/               Present
    └── animators/       Present
        ├── soulstones/  Present
        └── portals/     Missing
~/.local/share/lychd
├── core/                Missing
├── compositions/        Missing
├── lab/                 Missing
└── postgres/
    ├── data/            Missing
    └── snapshots/       Missing
~/.cache/lychd           Present

Present · Missing · Blocked
4 present · 6 missing

Database filesystem: btrfs · snapshots available
```

`Blocked` means something other than a folder, such as a file or a symlink, sits where a folder belongs. The reason follows the label. The [layout](covenants/13-layout.md#shared-layout) lists what each folder holds.

`status` exits with 0, or with 1 when a path is blocked. Colours are off when `NO_COLOR` is set or the output is not a terminal.
