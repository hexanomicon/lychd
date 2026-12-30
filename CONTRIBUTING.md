# Contributing

## Setup

LychD supports Python 3.13 through 3.15. Install `uv` and run `uv sync --locked` from the repo root to create the development environment with Python 3.15. Verify with `uv run --locked lychd --help`.
Use `make help` for repo commands and `make docs-build` for the strict documentation check.

The Publish documentation workflow deploys the static `site/` output to [hexanomicon.dev](https://hexanomicon.dev/) when `main` advances. Maintainers can also run the workflow manually from `main`.

For backend work, start the application with Litestar.

```sh
uv run --locked --extra server litestar --app lychd.app:create_app run --host 127.0.0.1 --port 7134
```

Set the listener host, port, HTTP worker count, and reload on the Litestar command line. The [layout](docs/covenants/13-layout.md#user-directories) lists where `lychd.toml` lives on each OS. Set `[server.database].url` or `SERVER__DATABASE__URL` to enable PostgreSQL.
The HTTP and Vite listeners reserve their configured ports even while stopped. Database connections and remote providers can target the same port number.
Standalone CLI commands print their results to stdout. Diagnostic logs go to stderr as readable text on a terminal and as JSON when redirected.
Server logs use JSON outside a terminal by default. Use `[server.logging].json_format` to choose the server log format explicitly.

### Altar

Altar is the SvelteKit client in `src/clients/web`. With Node.js 24 installed, `make deps` installs its locked dependencies.

```sh
npm --prefix src/clients/web run dev    # serve at http://127.0.0.1:5173
npm --prefix src/clients/web test       # run the tests, no backend needed
npm --prefix src/clients/web run check  # check types and Svelte code
npm --prefix src/clients/web run build  # write the static site to src/clients/web/build
```

The development server sends API requests to Vessel at `127.0.0.1:7134`. Start Vessel with an operator token and enter the same token in Altar, which keeps it until the browser tab closes. With `LYCHD_CODEX_MODE=writable`, Altar can save, which changes the `lychd.toml` of the account that runs Vessel. Without it, Vessel refuses every change.

```sh
LYCHD_CODEX_MODE=writable SERVER__WEB__NEXUS_OPERATOR_TOKEN=dev-operator uv run --locked --extra server litestar --app lychd.app:create_app run --host 127.0.0.1 --port 7134
```

To work without Vessel, open Altar on the mock API at `http://127.0.0.1:5173/nexus/paths?mock=usual`. Mock changes last until the browser tab closes, and reloading an address without `?mock=` returns to Vessel. Use a state from the table instead of `usual` to see a less common case. App code lives in `src/`, the mock API in `mocks/` and tests in `tests/`. [Frontend](docs/covenants/15-frontend.md) explains the structure.

| State | What it shows |
| --- | --- |
| `writable` | A Codex that saves changes at once |
| `restart-only` | A writable Codex that takes effect when Vessel restarts |
| `save-fails` | A first save that fails |
| `draft-refused` | A draft the host refused, and an expired sign-in link |
| `reactor-down` | An unreachable Reactor |
| `as-viewer` | Altar as a user who holds only the Viewer Sigil |
| `as-manager` | Altar as a user who manages access but is not an Owner |
| `solo` | An instance with only its owner |

### Altar API client

After changing an HTTP endpoint, run `make types` to regenerate the TypeScript declarations from Vessel's OpenAPI schema and `npm --prefix src/clients/web run check` to check the client. Include the updated declarations in the same change as the endpoint.

### Background worker

With PostgreSQL configured, apply the database migrations and start the queue worker in a separate terminal.

```sh
uv run --locked --extra server litestar --app lychd.app:create_app database upgrade
uv run --locked --extra server litestar --app lychd.app:create_app queues run
```

`[server.jobs].max_concurrency` limits the number of tasks running at once in each queue worker and defaults to 1.

Submit an on-demand worker probe with `litestar --app lychd.app:create_app worker-probe` in the server environment. Pass the printed UUID to `litestar --app lychd.app:create_app worker-probe UUID` to read its status. A completed result identifies the worker that read its own task from PostgreSQL.

With a Docker-compatible container runtime available, `make test-worker` runs the full check against a fresh PostgreSQL container.

## Pull Requests

Branch from `dev` and open PRs against `dev`. Update affected docs, navigation, and rules in the same PR.
Review the diff, report the checks you ran, and get one human approval before merging.
Maintainers promote verified changes from `dev` to `main`.
