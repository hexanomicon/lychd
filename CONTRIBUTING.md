# Contributing

## Setup

LychD supports Python 3.13 through 3.15. Install `uv` and run `uv sync --locked` from the repo root to create the development environment with Python 3.15. Verify with `uv run --locked lychd --help`.
Use `make help` for repo commands and `make docs-build` for the strict documentation check.

The Publish documentation workflow deploys the static `site/` output to [hexanomicon.dev](https://hexanomicon.dev/) when `main` advances. Maintainers can also run the workflow manually from `main`.

For backend work, start the application with Litestar.

```sh
uv run --locked --extra server litestar --app lychd.app:create_app run --host 127.0.0.1 --port 7134
```

Set the listener host, port, HTTP worker count, and reload on the Litestar command line. The [layout](docs/covenants/13-layout.md#user-directories) lists where `lychd.toml` lives on each OS. Set `[server.database].profile` to `postgres` to enable PostgreSQL. A database password is never a setting. Vessel reads it from the file under `/run/secrets` that `[server.database].password_secret` names, and `SERVER__DATABASE__URL` and `SERVER__DATABASE__PASSWORD` are refused. A Vessel with PostgreSQL therefore runs in its container, as described under [Vessel image](#vessel-image). On the host, `SERVER__DATABASE__PROFILE=memory` runs Vessel without a database.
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

App code lives in `src/`, the mock API in `mocks/` and tests in `tests/`. Altar uses the mock API until Vessel serves the real one. Mock changes last until the browser tab closes. Add a state from the table to the address, such as `?mock=writable`. [Frontend](docs/covenants/15-frontend.md) explains the structure.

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

The queue worker, called the Ghoul, runs inside Vessel's container. The supervisor starts it after HTTP accepts connections, restarts it when it crashes, and records its state for `GET /health/ready`. `[server.jobs].max_concurrency` limits the number of tasks running at once in each queue worker and defaults to 1.

Submit an on-demand worker probe in the running container with `python -m litestar --app lychd.app:create_app worker-probe`. Pass the printed UUID to `worker-probe UUID` to read its status. A completed result identifies the worker that read its own task from PostgreSQL. `make test-vessel` does this against a disposable PostgreSQL container, as part of the checks under [Vessel image](#vessel-image).

### Vessel image

`make image` builds the Vessel image as `localhost/lychd:latest` with Podman. The image holds no secret and no `lychd.toml`, and credentials reach it as files under `/run/secrets`. The same image runs two commands. `python -m lychd.runtime` starts HTTP and then the Ghoul, and `lychd db prepare` runs the migrations as the table owner. A normal start never migrates. After changing the `Containerfile`, the start sequence or the database settings, run `make image` and then `make test-vessel`. The test migrates a disposable PostgreSQL container, starts Vessel from the image with its credentials as mounted files, and checks the grants, readiness, a job that the Ghoul completes, a killed Ghoul, a stopped database, an unmigrated database and a clean stop. With Podman, set `DOCKER_HOST` to the Podman socket and `TESTCONTAINERS_RYUK_DISABLED=true` first.

## Pull Requests

Branch from `dev` and open PRs against `dev`. Update affected docs, navigation, and rules in the same PR.
Review the diff, report the checks you ran, and get one human approval before merging.
Maintainers promote verified changes from `dev` to `main`.
