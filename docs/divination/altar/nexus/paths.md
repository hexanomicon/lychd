---
title: Paths
description: Which folders and files the agent may read and write, and how the operator shares or unshares them from the page or lychd.toml.
icon: material/folder-cog-outline
---

# :material-folder-cog-outline: Paths

> _Mark the folder once._

!!! summary "Introduction"
    The Paths page shows every folder and file the agent may use, in two columns: read-only and read-write. The operator shares or unshares a folder or a single file on the page; LychD saves the change to `lychd.toml`, which can also be edited by hand.

## Folders

| Folder | Access | Source |
| --- | --- | --- |
| Crypt, the LychD data folder (`~/.local/share/lychd` on Linux) | Read-write | Always shared |
| Folders and files in `work_sources` | Read-write | The page or `lychd.toml` |
| Codex, the LychD configuration folder (`~/.config/lychd`) | Read-only | Always shared |
| LychD cache (`~/.cache/lychd`) | Read-only | Always shared |
| Models folder (`models_dir`, default `~/models`) | Read-only | `lychd.toml` |
| Folders and files in `library_sources` | Read-only | The page or `lychd.toml` |

The agent works in `lab/` inside Crypt unless told otherwise. The folders Crypt uses for the database (`postgres/`) and installed extensions (`extensions/`) are closed to the agent. The agent may read `lychd.toml` and `runes/` but never write them, even on macOS, where Codex and Crypt share one folder.

When shared folders are nested, the innermost one decides: a read-only library inside a read-write folder stays read-only.

## Sharing a folder or file

On the page, enter a path or choose one with **Browse**, pick **Read** or **Read-write**, and select **Allow**. The entry appears in its column and applies to the agent's next action. **Remove** stops sharing it. Only entries added this way or in `lychd.toml` can be removed; LychD's own folders stay. Sharing an entry with the other mode moves it to the other column.

LychD refuses to share:

- a path that does not exist, or is not absolute or under `~`
- the whole disk (`/`)
- a path inside a folder closed to the agent
- `lychd.toml` or `runes/` read-write

It also refuses any change while `LYCHD__LIBRARY_SOURCES` or `LYCHD__WORK_SOURCES` is set, because the environment overrides `lychd.toml` and the change would not apply.

LychD saves each change under `[lychd]` in `lychd.toml` and keeps the file's comments and layout. Entries under the home folder are stored as `~/…`. To edit by hand, list each path as absolute or starting with `~`:

```toml
[lychd]
library_sources = ["~/Documents/Blueprints", "~/Documents/References"]  # read-only
work_sources = ["~/Projects/drafts"]                                    # read-write
```

## How access is checked

Before every read, write or command, LychD resolves the path: it expands `~`, joins relative paths to the working folder, collapses `..` and follows symlinks. A symlink inside a shared folder that points outside is refused. These checks run inside LychD. An [OS sandbox](../../../sepulcher/coffin.md) will enforce the same rules later.

## Who can change access

The page uses these endpoints:

| Endpoint | Use |
| --- | --- |
| `GET /api/nexus/paths` | List the shared entries |
| `POST /api/nexus/paths` | Share a path, with body `{"path", "mode": "ro" or "rw"}` |
| `DELETE /api/nexus/paths?path=…` | Stop sharing a path |
| `GET /api/nexus/browse?path=…` | List a folder for **Browse**: names only, no file contents |

The agent cannot use these endpoints to widen its own access. Its commands make no network calls and cannot write `lychd.toml`.

LychD answers these endpoints only when the request's Host header is `127.0.0.1`, `localhost` or `::1`. A web page on another site cannot reach them, even through DNS rebinding. Request bodies must be JSON, which a cross-site page cannot send without a CORS preflight that LychD does not approve.
