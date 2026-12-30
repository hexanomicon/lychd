---
title: Paths API
description: The plan for connecting Nexus › Paths to Vessel. Covers the API, the two steps that replace the mock, saving to lychd.toml without a restart, tests, and what waits for locked mode and containers.
icon: material/power-plug-outline
---

# :material-power-plug-outline: Paths API

> _First the window, then the door._

!!! summary "Introduction"
    The third phase connects [Paths](paths.md) to Vessel. This is the plan as approved.

## Context

The Paths screens are finished but run on a mock API. Vessel can only report paths, and changing one means editing `lychd.toml` by hand and restarting. A bad hand edit (`~/Desktop/SQL queries.txt`) recently stopped Vessel from starting.

**Goal:** share a folder in Altar, see it in `lychd.toml`, read its files at once, and stop sharing it again, with no restart. This is the Paths part of issue #26, on branch `feature/nexus-paths-e2e`.

**Decided**

- Native Vessel first. Containers come later.
- Writable mode ships before locked mode. Locked stays the default, and writable is opt-in at startup.
- "Mount as" is hidden when Altar talks to Vessel.
- The existing operator token protects everything. There is no sign-in.

**Mac, Linux and Windows:** no separate version per OS is needed. The `system/{macos,linux,windows}` folders only hold default locations, and `get_paths()` picks the right one. All new code goes through it, and CI already runs the backend tests on all three. Only containers (`lychd bind`) are Linux-only. A teammate on Linux only needs to try it.

## API

| Request | Result |
| --- | --- |
| `GET /nexus/sandbox/paths` | The `PathsSnapshot` the UI already expects. Replaces today's `read_only` / `read_write` lists. |
| `GET /nexus/sandbox/paths/browse` | Unchanged |
| `GET /nexus/codex` | `CodexStatus`: the mode, with an empty draft |
| `PUT /nexus/sandbox/paths` `{path, access}` | 204. Shares a path or changes its access. |
| `DELETE /nexus/sandbox/paths?path=` | 204 |

- Refusals are 400 (invalid or missing path), 403 (protected path) and 409 (Codex locked, or `lychd.toml` invalid or not writable). Each carries a sentence the dialog shows as it is.
- Responses are `msgspec.Struct(rename="camel")` with `UNSET` for optional fields. I checked that this matches the UI types with no mapping code.

## Step 1: Altar shows real data

**Backend**

- `domain/altar/nexus/sandbox/paths/schemas.py`: replace `PathsView` with `PathEntry`, `Enforcement` and `PathsSnapshot`.
- New `domain/altar/nexus/sandbox/paths/snapshot.py`:
    - One list of LychD's own paths, from `get_paths()` and the `PATH_*` constants: workspace, Codex, models, cache, database (closed) and host approvals `reactor/` (closed). The UI rows and the `AccessPolicy` for step 2 both come from this list, so they cannot disagree.
    - Operator rows keyed by resolved path. A path in both lists shows once, as read-only, which matches `check_access`.
    - Enforcement is always "unverified", because nothing checks it yet.
- New `domain/altar/nexus/codex.py`: the status route.
- `config/settings.py`: `codex_mode()` returns writable only if `LYCHD_CODEX_MODE=writable` is set and the folder can be written. It is an environment variable because the design keeps this choice outside the Codex.
- `server/core.py`: register the new route. PR #45 edits the same list, so expect a small merge.

**Frontend**

- New `src/lib/api/vessel.ts`: `createVesselApi(token)` with `openapi-fetch`. It turns an error response into `Error(detail)` and a 404 from browse into `undefined`.
- New `OperatorToken` state (kept in `sessionStorage`) and a small `TokenPrompt.svelte`. A 401 clears the token, so the prompt returns.
- `routes/+layout.svelte`: use Vessel by default, and the mock only in development with `?mock=`. The demo becomes `/nexus/paths?mock=usual`.
- `vite.config.ts`: proxy `/nexus/sandbox` and `/nexus/codex` to `127.0.0.1:7134`.
- Two small additions to the API contract:
    - `customMounts` shows or hides **Mount as**. The mock keeps it.
    - `unavailable` lists views Vessel cannot serve. Users and Sigils then show as not built, instead of showing sample people.
- `codex.ts`: add `"not-used"` to `reactor`, so Altar neither claims a connection nor warns about one.
- `SharePathDialog.svelte`: `lookUp` compares names instead of full paths. Vessel returns resolved paths, so a typed path under a link such as `/tmp` on macOS would wrongly say "Nothing exists at this path."
- Run `make types`.

**You see:** your real folders and LychD's own paths at `http://127.0.0.1:5173/nexus/paths`.

## Step 2: Altar saves

**Backend**

- `config/settings.py`:
    - `LiveSettings` returns the current settings and reads `lychd.toml` again when the file's stamp changes. If a hand edit is invalid, it logs a warning and keeps the last good settings.
    - `update_sources(change)` holds a lock, edits only the two lists with `tomlkit` so comments survive, and saves through the existing `save_settings()`, which validates and replaces the file atomically. Update its `TODO(#26)`.
- `app.py`, `server/core.py`, `files.py`, `controllers.py`: routes take a function that returns the current settings, instead of the startup value. The file preview still pins resolved folders, now each time the lists change.
- `controllers.py`: `PUT` and `DELETE` call the existing `share_path()` and `unshare_path()`. Both opt out of CSRF, because a browser never adds the bearer token by itself.
- `grants.py` and `files.py`: allow single files, and name the reason in each refusal.

**Frontend**

- `vessel.ts`: connect `share` and `stopSharing`. The dialogs do not change.

**You see:** the full cycle, saved in `lychd.toml` and in force at once.

**Worth knowing**

- Sharing your whole home folder is refused, because LychD's database is inside it. The existing `share_path()` rule does this, and the UI only learns it on save.
- Until locked mode exists, a locked Vessel still shows **Stage change**, and saving answers "The Codex is locked. Start Vessel with LYCHD_CODEX_MODE=writable to save changes."

## Tests

Only cases the current suite would miss:

- **Backend integration** (`tests/integration/nexus/`):
    - Share, list, read a file, change access, stop sharing, then 403. The change survives a new `create_app()`, and comments survive in the file.
    - Refusals leave the file untouched: locked, closed path, missing path, invalid `lychd.toml`.
    - A hand edit takes effect without a restart, and an invalid one keeps the last good settings.
- **Backend unit:** `test_grants.py` accepts a file. Update the existing sandbox test to the new response.
- **Frontend:** `vessel.ts` against a stubbed `fetch` (token sent, refusal text passed on, 401 clears the token), plus one test that **Mount as** and Access are hidden. Existing UI tests keep using the mock.

## Docs

- `docs/altar/nexus/sandbox/paths.md`: move what now works from Planned API to Current API.
- `docs/altar/nexus/index.md`: Sandbox API is no longer read-only, and changed grants need no restart.
- `docs/covenants/15-frontend.md`, `docs/altar/implementation/index.md`, `CONTRIBUTING.md`: how to run Altar with Vessel or with the mock, and `LYCHD_CODEX_MODE`.

## Not in this work

- **Next PR, locked mode:** a draft under `shared/`, discard, and `lychd apply`.
- Containers, Reactor, Mount as, sign-in, Vessel serving the built UI, and the Files tab.
- **To settle in #26:** the issue says a Nexus edit cannot grant a new mount, while the Paths page says writable mode needs no approval. This only matters for containers, where `policy.toml` still blocks it.

## Verification

```sh
LYCHD_CODEX_MODE=writable SERVER__WEB__NEXUS_OPERATOR_TOKEN=dev-operator SERVER__WEB__NEXUS_READ_TOKEN=dev-read \
  uv run --locked --extra server litestar --app lychd.app:create_app run --host 127.0.0.1 --port 7134
npm --prefix src/clients/web run dev
```

To keep your real `lychd.toml` safe, I test with a temporary `HOME`. Then you try it with your own.

1. Open `/nexus/paths`. A wrong token brings the prompt back, and `dev-operator` shows the list.
2. Share a folder read-only. It shows **Active**, and `lychd.toml` has its full path.
3. Read a file in it through `/nexus/files` in Swagger, without a restart.
4. Make it read and write, then stop sharing. The same read now returns 403.
5. Try `~` and the database folder. Each shows its reason and saves nothing.
6. Start without `LYCHD_CODEX_MODE`. Saving explains that the Codex is locked.
7. Open `/nexus/paths?mock=usual`. The demo works as before.

Checks: `make lint`, `make test`, `make types` with no diff left, web `check`, `test` and `build`, `make docs-build`.

**Way of working:** I stop after each step so you can try it. I commit only when you ask.
