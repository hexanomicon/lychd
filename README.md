# LychD

The Dark Arts of LLMs.

Ask questions about your own PDF and Word (.docx) files. A local model running on your machine
answers and cites the file and page. Nothing leaves your machine.

> Status: backend + command line only. The Chat and Settings screens are not built yet.
> Only macOS (Apple Silicon) has been tested so far. Windows and Linux should work but are untested;
> see [Platform notes](#platform-notes).

## What you need

| | |
|---|---|
| [uv](https://docs.astral.sh/uv/getting-started/installation/) | Installs Python 3.13 and the backend's packages for you |
| [Podman](https://podman.io/docs/installation) **or** [Docker](https://docs.docker.com/get-docker/) | Runs the database (Postgres + pgvector) in a container |
| Disk | About 4 GB (models 3.1 GB, database image, llama.cpp) |
| Memory | 16 GB recommended; 8 GB is tight |
| `make` (optional) | Shortcuts below. Not on Windows by default; use the `uv run` commands instead |

The container engine must be **running** before `setup` and `start`:

- **Podman on macOS or Windows:** `podman machine init` (first time only), then `podman machine start`
- **Docker on macOS or Windows:** open Docker Desktop
- **Docker on Linux:** the daemon must be running and your user must be able to run `docker info`
  without `sudo` (add yourself to the `docker` group, then log out and back in)
- **Podman on Linux:** nothing to start

## Run it

```sh
git clone <repo-url> && cd lychd-new

make setup        # once: downloads llama.cpp, two models (3.1 GB) and the database image
make start        # starts everything; leave it running. Ctrl-C stops it all
```

In a second terminal:

```sh
cd backend
uv run lychd ingest ~/Documents/some-folder     # index PDF/.docx files or folders
uv run lychd ask "What does the report say about X?"
```

Without `make` (e.g. Windows), run the same commands from `backend/`:

```sh
cd backend
uv run lychd setup
uv run lychd start
```

The first `start` takes a little longer while the models load. You'll see
`LychD is running at http://127.0.0.1:7700` when it's ready.

## Commands

| Command | What it does |
|---|---|
| `lychd setup` | Download everything LychD needs. The only command that uses the internet. Safe to re-run; it resumes interrupted downloads |
| `lychd start` | Start the database, both models and the API. Ctrl-C stops everything |
| `lychd stop` | Stop LychD from another terminal, or clean up after a crash |
| `lychd ingest <paths…>` | Index files and folders. Unchanged files are skipped. `--dump` shows the extracted text without indexing |
| `lychd ask "<question>"` | Answer with `[n]` citations. `--all` lists every retrieved passage |
| `lychd search "<question>"` | Show the best-matching passages, without an answer |
| `lychd status` | What's running and how much disk each part uses |
| `lychd uninstall` | Delete everything LychD downloaded or created (asks first) |

Inside `backend/`, prefix each with `uv run`. `make setup | start | stop | status | test` work from
the repo root.

## Where things live

Everything LychD creates is in one place, so it's easy to see and remove:

- `~/.lychd/` (change with `LYCHD_HOME`): `runtime/` (llama.cpp), `models/`, `secrets/` (database
  password), `logs/`, `run/`
- In Podman/Docker: the container `lychd-postgres`, the volume `lychd-pgdata` (your index) and the
  `pgvector` image, all labelled `app=lychd`

`lychd uninstall` removes all of these. It leaves the repo, `backend/.venv`, Podman/Docker and uv's
cache (`uv cache clean`).

## Settings (environment variables)

| Variable | Default | Use |
|---|---|---|
| `LYCHD_HOME` | `~/.lychd` | Where LychD keeps its files |
| `LYCHD_API_PORT`, `LYCHD_PG_PORT`, `LYCHD_CHAT_PORT`, `LYCHD_EMBED_PORT` | 7700–7703 | Change a port that's already taken |
| `LYCHD_CONTAINER_ENGINE` | first running of `podman`, `docker` | Force one engine |
| `LYCHD_LLAMA_VARIANT` | `metal` on macOS, `vulkan` on Windows/Linux | Set to `cpu` if the GPU build won't start. Set it for **both** `setup` and `start` |
| `LYCHD_LLAMA_SERVER` | (downloaded build) | Use your own `llama-server` binary |

All servers listen on `127.0.0.1` only, so LychD can't be reached from other machines.

## Troubleshooting

- **"needs Podman or Docker running"**: start your engine (see above), then re-run.
- **"port … is used by another program"**: set the port variable it names to a free port.
- **A model "exited during startup"**: the message shows the end of `~/.lychd/logs/llama-*.log`.
  On Windows/Linux without a working Vulkan driver, re-run setup and start with
  `LYCHD_LLAMA_VARIANT=cpu` (PowerShell: `$env:LYCHD_LLAMA_VARIANT="cpu"`).
- **"Missing: … Run `lychd setup` first"**: setup didn't finish, or you switched engines
  (Podman ↔ Docker) since; run `setup` again.
- **Image-only PDF pages** are skipped (no OCR yet). `ingest` lists them.

## Platform notes

- **macOS Apple Silicon:** tested. Uses the GPU (Metal).
- **macOS Intel:** should work; expect slower answers.
- **Windows / Linux (x64):** untested. Uses the Vulkan build of llama.cpp by default, which needs a
  GPU driver with Vulkan support. Linux builds are the official Ubuntu ones and need a recent glibc.

## Development

```sh
make test                      # unit tests; no services needed
cd backend && uv add <pkg>     # add a dependency (uv.lock is committed)
```

See [CLAUDE.md](CLAUDE.md) for the code map and project rules.
