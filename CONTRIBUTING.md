# Contributing

## Setup

LychD supports Python 3.13 through 3.15. Install `uv` and run `uv sync --locked` from the repo root to create the development environment with Python 3.15. Verify with `uv run --locked lychd --help`.
Use `make help` for repo commands and `make docs-build` for the strict documentation check.

The Publish documentation workflow deploys the static `site/` output to [hexanomicon.dev](https://hexanomicon.dev/) when `main` advances. Maintainers can also run the workflow manually from `main`.

For backend work, configure PostgreSQL and apply migrations before starting Vessel. Set `[server.database].url` in `lychd.toml` or set `[server.database].host` and the individual connection fields. Use `uv run --locked lychd config-path` to locate the file. LychD settings come from that file and model defaults.

For file-backed credentials, set `[server.database].password_file` and `[server.web].secret_key_file` to absolute paths as needed. [Nexus bearer credentials](docs/altar/nexus/index.md#file-preview) use separate files.

When upgrading an older `lychd.toml`, remove `default_soulstone_mounts` and `alliances` from `[lychd]` if present. `models_dir` still selects the host model directory.

```sh
uv run --locked --extra server litestar --app lychd.app:create_app database upgrade
uv run --locked --extra server litestar --app lychd.app:create_app run --host 127.0.0.1 --port 7134
```

Set the listener host, port, HTTP worker count, and reload on the Litestar command line.
The HTTP and Vite listeners reserve their configured ports even while stopped. Database connections and remote providers can target the same port number.
Standalone CLI commands print their results to stdout. Diagnostic logs go to stderr as readable text on a terminal and as JSON when redirected.
Server logs use JSON outside a terminal by default. Use `[server.logging].json_format` to choose the server log format explicitly.

### Altar API client

With Node.js 24 installed, `make deps` installs the locked Altar dependencies. After changing an HTTP endpoint, run `make types` to regenerate the TypeScript declarations from Vessel's OpenAPI schema and `npm --prefix src/clients/web run check` to check the client. Include the updated declarations in the same change as the endpoint.

### Background worker

After applying the database migrations, start the queue worker in a separate terminal.

```sh
uv run --locked --extra server litestar --app lychd.app:create_app queues run
```

`[server.jobs].max_concurrency` limits the number of tasks running at once in each queue worker and defaults to 1.

Submit an on-demand worker probe with `litestar --app lychd.app:create_app worker-probe` in the server environment. Pass the printed UUID to `litestar --app lychd.app:create_app worker-probe UUID` to read its status. A completed result identifies the worker that read its own task from PostgreSQL.

With a Docker-compatible container runtime available, `make test-worker` runs the full check against a fresh PostgreSQL container.

## Pull Requests

Branch from `dev` and open PRs against `dev`. Update affected docs, navigation, and rules in the same PR.
Review the diff, report the checks you ran, and get one human approval before merging.
Maintainers promote verified changes from `dev` to `main`.
