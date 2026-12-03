# LychD

LychD v1 lets a user ask questions about their own PDF and Word files. A local model running on
their machine answers.

This repo is a from-scratch rebuild of v1. The original LychD codebase is kept separately as a
reference only. Don't port code from it wholesale.

## v1 scope

- **Input:** PDF and Word files.
- **Two screens:**
  - **Chat:** ask questions, with on/off toggles for which folders and drives are included.
  - **Settings:** download, select and delete local models.
- **One command** starts and stops everything.
- **OS independent:** must work on macOS, Windows and Linux. Don't assume one OS.

Anything not listed here is out of scope for v1. Ask before adding features, screens or settings.

## Stack

| Part | Tech | Status |
|---|---|---|
| Backend + CLI | Python 3.13, Litestar, uv (`backend/`) | RAG core done (ingest, search, ask) |
| Frontend | Svelte | Not started |
| Storage and search | Postgres 18 + pgvector, in a Podman/Docker container | Done |
| Model runtime | llama-server (official llama.cpp release) + GGUF models, native | Done |

## How LychD runs

`lychd start` runs four processes, all on `127.0.0.1`:

| Process | Port | Env var |
|---|---|---|
| API (Litestar/uvicorn, inside the launcher) | 7700 | `LYCHD_API_PORT` |
| Postgres + pgvector (container `lychd-postgres`) | 7701 | `LYCHD_PG_PORT` |
| llama-server, chat (Qwen3-4B-Instruct-2507) | 7702 | `LYCHD_CHAT_PORT` |
| llama-server, embeddings (Qwen3-Embedding-0.6B) | 7703 | `LYCHD_EMBED_PORT` |

Models run natively, not in a container, so they can use the GPU (a container on macOS has no
Metal). Only Postgres runs in a container.

**Isolation.** Everything LychD downloads or creates must be visible, measurable and removable
(`lychd status`, `lychd uninstall`):
- **Files** live under `~/.lychd` (override: `LYCHD_HOME`): `runtime/` (llama.cpp), `models/`,
  `secrets/`, `logs/`, `run/`.
- **Container resources** are named `lychd-*` and labelled `app=lychd`: the container, the volume
  `lychd-pgdata` (database) and the pinned pgvector image.

## Code map (`backend/src/lychd/`)

| Area | Files |
|---|---|
| Entry points | `main.py` (`lychd` command), `app.py` (HTTP API) |
| Command line | `cli/commands.py` (subcommands, arguments), `cli/base.py` (calls to the running API) |
| Configuration | `config/settings.py` (paths, ports: env vars), `config/constants.py` (host, DB names, image pin) |
| Models | `domain/models/`: `catalog.py` (GGUF pins), `runtime.py` (llama.cpp build), `llm.py` (clients) |
| Indexing | `domain/indexing/`: `parse.py` (pypdfium2, python-docx) → `chunk.py` → `ingest.py` |
| Asking | `domain/answering/`: `retrieve.py` (vector + full-text, RRF) → `answer.py` (prompt, `[n]` citations) |
| Start, stop, remove | `domain/orchestration/`: `launcher.py` (setup/start/stop), `housekeeping.py` (status, uninstall) |
| Host services | `system/services/`: `procs.py` (the only OS-specific code), `container.py`, `download.py`, `credentials.py` |
| Database | `db/postgres.py` (connections, migration runner), `db/migrations/*.sql` (numbered, applied at start) |

Imports point downward: `main`/`cli`/`app` → `domain` → `db` → `system` → `config`. The one
exception is `launcher.py`, which imports `app.py` in order to serve it.

## Commands

- `make setup`: download llama.cpp, the models and the database image (once)
- `make start`: start everything; Ctrl-C stops it
- `cd backend && uv run lychd ingest <files or folders>`, then `uv run lychd ask "<question>"`
- `make status`: what's running and disk use; `uv run lychd uninstall` removes everything
- `make test`: unit tests (no services needed)
- `cd backend && uv add <package>`: add a dependency (`uv.lock` is committed)

## Rules

- Bind servers to `127.0.0.1` only, never `0.0.0.0`. LychD must not be reachable from other
  machines.
- Documents, questions and answers stay on the user's machine. Use the local model, never a cloud
  LLM API. `lychd setup` is the only command that uses the network.
- Never install anything system-wide (no Homebrew/apt packages, PATH changes or OS services).
  New files go under `LYCHD_HOME`. New container resources get the `app=lychd` label.
- Pin every download (llama.cpp build, model commit, image digest) with a sha256 or digest.
- New dependencies need a permissive license. No AGPL (e.g. PyMuPDF).
- The container engine (Podman or Docker) is the one prerequisite the user installs. How to ship
  or guide that install on each OS is not decided yet. Ask before choosing an approach.
