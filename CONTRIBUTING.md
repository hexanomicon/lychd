# Contributing

## Setup

Install `uv`, then run `uv sync --locked` from the repo root. Verify with `uv run --locked lychd --help`.
Use `make help` for repo commands. For docs changes, run `uv run --locked --group docs zensical build --strict`.

For backend work, run `uv sync --locked --extra server`, then `uv run --locked --extra server lychd serve`.
Use `uv run --locked lychd config-path` to locate `lychd.toml`. Set `[server]` `host` and `port` there,
or override them with `SERVER__HOST` and `SERVER__PORT`. Set `[server.database].url` or `SERVER__DATABASE__URL`
to enable PostgreSQL.
CLI diagnostics go to stderr in text by default. Server logs use JSON outside a terminal by default.
Use `[server.logging].json_format` to choose the format explicitly.

## Pull Requests

Branch from `dev` and open PRs against `dev`. Update affected docs, navigation, and rules in the same PR.
Review the diff, report the checks you ran, and get one human approval before merging.
Maintainers promote verified changes from `dev` to `main`.
