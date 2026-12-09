# Contributing

## Setup

Install `uv`, then run `uv sync --locked` from the repo root. Verify with `uv run --locked lychd --help`.
Use `make help` for repo commands. For docs changes, run `uv run --locked --group docs zensical build --strict`.

For backend work, start the application with Litestar.

```sh
uv run --locked --extra server litestar --app lychd.app:create_app run --host 127.0.0.1 --port 7134
```

Set the listener host, port, workers, and reload on the Litestar command line. Use
`uv run --locked lychd config-path` to locate `lychd.toml`. Set `[server.database].url` or
`SERVER__DATABASE__URL` to enable PostgreSQL.
Server logs use JSON outside a terminal by default.
Use `[server.logging].json_format` to choose the format explicitly.

To try the agent sandbox by hand, run `make dev` and open <http://127.0.0.1:7134/dev/nexus>.
It serves in debug mode (`SERVER__WEB__DEBUG=true`), which registers a test page for the Nexus
Paths and Execution views and its Try it endpoints. Those endpoints run commands and read and write
files through the sandbox guards, so they exist only in debug mode. Folders and files allowed on the
Paths tab are saved to `library_sources` and `work_sources` in `lychd.toml`. See
[Paths](docs/divination/altar/nexus/paths.md).

## Pull Requests

Branch from `dev` and open PRs against `dev`. Update affected docs, navigation, and rules in the same PR.
Review the diff, report the checks you ran, and get one human approval before merging.
Maintainers promote verified changes from `dev` to `main`.
