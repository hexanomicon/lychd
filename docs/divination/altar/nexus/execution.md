---
title: Execution
description: How the agent runs commands, and which commands it may run.
icon: material/console-network-outline
---

# :material-console-network-outline: Execution

> _Name the tools before the work._

!!! summary "Introduction"
    The Execution page shows how the agent runs commands: the mode, the sandbox, the limits and the command allowlist. Like [Paths](paths.md), it is a view of `lychd.toml`.

## Command allowlist

The agent may run only commands from the LychD catalog. The operator can switch catalog commands off but cannot add others. Every command in the catalog touches only the files named in its arguments, so LychD can check each one against [Paths](paths.md).

| Access | Commands |
| --- | --- |
| Read | `ls`, `cat`, `head`, `tail`, `wc`, `grep`, `sort`, `diff`, `test` |
| Write | `mkdir`, `touch`, `mv` |
| Read sources, write the destination | `cp`, `uniq` |
| No files | `echo`, `pwd`, `true` |

Options that write elsewhere, read an unchecked file, follow symlinks or run another program are refused, for example `sort -o`, `cp -t`, `cp -L`, `grep -f` and `grep -R`.

Interpreters such as `python` and `node`, and tools such as `git`, `find`, `sed` and `awk`, can open any file the user can, so they stay out of the catalog until an OS sandbox confines them.

## How commands run

- No shell: no pipes, redirections, globs or variables. Each argument reaches the program as written.
- Programs come from `/usr/bin` and `/bin` only, so a file in a shared folder cannot stand in for one.
- The working folder must be shared. By default it is `lab/` inside Crypt.
- The environment holds only `PATH`, `HOME` and `LANG`. The command gets no input.
- The command stops at the time limit, and output beyond the cap is cut.

## Configuration

```toml
[execution]
mode = "native"          # native | containerized
sandbox = "none"         # an OS sandbox such as nono comes later
timeout_seconds = 60
max_output_bytes = 65536
allowed_commands = ["ls", "cat", "head", "tail", "grep", "mkdir", "touch", "cp", "mv"]
```

Leave out `allowed_commands` to switch on the whole catalog. A name outside the catalog stops LychD from loading its settings.

The page reads `GET /api/nexus/execution`, which lists the whole catalog with each command marked as switched on or off.
