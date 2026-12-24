---
title: Paths
description: The full plan for the first Altar phase, covering the shared layout and Nexus › Paths. Lists the decisions, folder structure, design points, six checkpoints, test cases, verification steps, and what the phase leaves out.
icon: material/clipboard-list-outline
---

# :material-clipboard-list-outline: Paths

> _The first gate teaches the rest._

!!! summary "Introduction"
    Altar UI, phase 1: shell and Nexus › Paths. This is the plan as approved, and all six checkpoints are built.

    The result differs in three places. The branch is `feature/implementing-paths-frontend`. `ChangePathDialog` confirms both access changes and **Stop sharing**, so there is no `StopSharingDialog`. Dim text and primary buttons use other colors than the mockups, to reach the contrast in the [Frontend requirements](../../covenants/15-frontend.md#requirements).

## Context

Issue #11 asks for the Nexus and Settings views in SvelteKit on a mocked API. #10 (the designs) is still open, but Paths is fully designed and merged to `dev`. This phase builds the shared Altar layout and takes **Paths** from list to saved change. Later views then reuse the same layout, components, edit flow and mock setup.

**Decisions made**

- Work in `src/clients/web`, on a new branch `feature/11-nexus-paths-ui` from `dev`.
- Native CSS and our own components, no UI library.
- Snapshot time, Codex mode and staged count go in the Nexus sidebar. Paths keeps only its Enforcement status.
- **Review draft** is a simple dialog listing staged changes, each with **Discard this change**.
- Where a mockup and the docs text differ, the text wins: **Share path** (not "Share folder"), a **Mounted in** column, no OS-account banner.

**Way of working:** stop after every checkpoint, show the result, and wait for a go-ahead. Commit only when told to.

## Folder structure

App code, mocks and tests are three separate folders.

```
src/clients/web/
├── src/                        app code only
│   ├── styles/                 tokens.css, base.css
│   ├── routes/                 thin: each page only mounts a view
│   │   ├── +layout.svelte      Altar shell; the only file that imports mocks
│   │   └── nexus/
│   │       ├── +layout.svelte  Nexus sidebar
│   │       └── paths/+page.svelte
│   └── lib/
│       ├── api/                types and interfaces the views call (no mock code)
│       ├── components/         shared, knows nothing about Nexus
│       │   ├── layout/         AltarShell, GlobalNav, SectionNav, SidePanel
│       │   ├── controls/       Button, Chip, Icon, TextField, RadioCards
│       │   ├── list/           ListSection, ListRow
│       │   ├── dialog/         Dialog, ChangePreview, BeforeAfter
│       │   └── inspector/      InspectorHeader, InspectorSection, KeyValue
│       ├── state/              edit.svelte.ts (edit, cancel, save, retry)
│       └── nexus/
│           ├── navigation.ts   sidebar entries
│           ├── codex/          CodexStatus, ReviewDraftDialog (used by every Nexus view)
│           └── paths/          PathsView, PathInspector, SharePathDialog, PathPicker,
│                               StopSharingDialog, rules.ts
├── mocks/                      mock API only
│   ├── index.ts                createMockApi()
│   ├── codex.ts                active values + staged draft, kept in sessionStorage
│   ├── paths.ts                Paths operations
│   ├── scenarios.ts            writable, save-fails, reactor-down
│   └── fixtures/               sample paths and folder tree
└── tests/                      tests only
    ├── setup.ts
    ├── support/                render helper
    ├── unit/                   rules, mock persistence, import boundary
    └── nexus/paths/            UI tests
```

**Import rule:** `mocks` and `tests` may import from `src`. `src/lib` never imports from `mocks` or `tests`. One short test enforces this.

## Main design points

- **API seam:** `src/lib/api/` defines `CodexApi` (status, staged changes, discard) and `PathsApi` (list, browse, share, stop sharing). Views get them through Svelte context. #26 replaces the mock by changing one line in `routes/+layout.svelte`.
- **`share` also changes access**, as the docs describe, so there is one save path instead of two.
- **`rules.ts`** holds pure functions: why a path is refused, and which access applies when paths are nested (nearest rule wins). The dialogs use them for early feedback, and the mock reuses them for its second check on save.
- **`edit.svelte.ts`** is the one edit flow. It keeps the original value for cancel, and keeps the input and shows the error when a save fails.
- **Routes:** the UI uses `/nexus/paths`, because the backend already serves its API at `/nexus/sandbox/paths` and the two would clash.
- **Views not built yet** (Bridge, Atlas, Loom, Orb, other Nexus pages, other side-panel tabs) appear in navigation as disabled. No placeholder pages. A2A stays out of the sidebar until PR #29 merges.

## Reused, not rewritten

| Source | What we take |
| --- | --- |
| `../mockups-src/nexus-paths.html` | Exact colours, sizes, icon paths, sample data and wording |
| `../lychd-old/clients/web` | Dependency versions known to work together, static-build Vite config, `tools/openapi` workspace, boundary-test idea |
| `src/lib/api/openapi.d.ts` | `FolderListing` and `FolderEntry` types for the path picker |

The `tools/openapi` workspace is needed because SvelteKit 3 requires TypeScript 6 while `openapi-typescript` requires TypeScript 5. `make types` must keep working unchanged.

## Checkpoints

### 1. Project setup
- SvelteKit static build, strict TypeScript, Vitest with Testing Library, `styles/`.
- Scripts: `dev`, `build`, `test`, `check`, `generate`.
- Add the commands to `CONTRIBUTING.md`, and `test` and `build` to the existing web step in `.github/workflows/python.yml`.
- **You see:** a blank dark page, with every command passing.

### 2. Altar shell
- Global navigation with the Bridge entry, Nexus sidebar and right panel, all collapsible.
- Shared `Icon`, `Button` and `Chip`.
- **You see:** the full layout around an empty Paths page.

### 3. Paths, read only
- Mock API with sample data, both path groups, all row statuses, and Codex status in the sidebar.
- Inspector: opens on row select. Escape closes it and returns focus to the row. In a narrow window it replaces the list, with **Back**.
- **You see:** the Paths list and Inspector with mock data.

### 4. Share a path and change access
- Shared `Dialog` and edit flow; path picker, **Mount as**, live **After this change** preview, refusal reasons.
- **Make read only** and **Make read and write** from the Inspector.
- **You see:** a new path appear as **Staged** and survive leaving the view and refreshing.

### 5. Stop sharing and review the draft
- **Stop sharing** with access before and after, including access that remains through a parent folder.
- **Review draft** dialog with **Discard this change**.
- **You see:** the whole edit cycle, including undoing it.

### 6. Finish
- Writable and Reactor-unreachable states, keyboard pass, comparison with the mockups.
- Docs: update `docs/altar/nexus/sandbox/paths.md` (status location, Review draft, what the real backend must provide) and record the frontend decision in the empty `docs/covenants/15-frontend.md`.
- **You see:** a branch ready for a PR to `dev`.

## Tests

UI tests act as a user would: click, type, and read the screen.

| Case | Share | Change access | Stop sharing |
| --- | --- | --- | --- |
| Saved change is there when the view reopens | ✓ | ✓ | ✓ |
| Cancel keeps the original | ✓ | ✓ | ✓ |
| Failed save keeps the edit, and retry works | ✓ | ✓ | ✓ |

Also covered: discarding a staged change, Inspector focus, each refusal reason, nested access, and mock data surviving a refresh.

## Verification

At every checkpoint, from the repo root:

```sh
npm --prefix src/clients/web run check
npm --prefix src/clients/web test
npm --prefix src/clients/web run build
npm --prefix src/clients/web run dev     # http://127.0.0.1:5173/nexus/paths
```

- Compare the screen with the matching image in `docs/assets/altar/nexus/` at 1600×920.
- Try other states by adding `?mock=writable`, `?mock=save-fails` or `?mock=reactor-down` to the URL.
- Checkpoint 1: run `make types` and confirm `openapi.d.ts` is unchanged.
- Checkpoint 6: run `make docs-build` and `make codespell`.

**To confirm in checkpoint 4:** whether the test environment (jsdom) supports the browser's built-in modal dialog. If not, `tests/setup.ts` gets a small stand-in; app code stays the same.

## Not in this phase

- Overview, Execution, Animators, Access, A2A and personal Settings.
- **Open in Files**: shown disabled, because the Files tab belongs to #15.
- Changing the models folder from Paths: the docs allow it, but no screen is designed.
- The Animators docs still put Codex status in the page header. Fix them when those views are built.
- Real backend calls (#26), and Vessel serving the built UI. Until then the build includes the mock API.
