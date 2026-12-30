---
title: Frontend
description: How the Altar web client is built with SvelteKit. Covers its folders, shared components, mock API, edit flow, and tests.
icon: material/language-html5
---

# :material-language-html5: Frontend

> _The hand asks, the Vessel answers._

!!! summary "Introduction"
    Altar is the web client in `src/clients/web`. Its views share one layout and one way of editing, and they run without Vessel. This Covenant defines how the code is organized so that a new view adds only what is unique to it.

## Requirements

1. **Shared parts** — views use the same layout, lists, dialogs, and form controls.
2. **Replaceable API** — replacing the mock API with Vessel changes no view.
3. **Separate folders** — app code, the mock API, and tests stay apart, and app code depends on neither of the others.
4. **No backend needed** — development and tests run without Vessel.
5. **Safe edits** — cancelling an edit keeps the original value, and a failed save keeps the edit for another attempt.
6. **Keyboard and screen readers** — every action works from the keyboard, every control has a name, and text has a contrast of at least 4.5:1.
7. **Static files** — the build needs no Node.js server.
8. **Few dependencies** — a dependency must save more work than it adds.

## Decision

Altar uses **SvelteKit** with Svelte 5 and strict TypeScript. The static adapter builds a single-page app for R7. Styles are native CSS scoped to each component, with colors and sizes in `src/styles/tokens.css`. Altar has its own components instead of a UI library (R8).

### Structure

| Folder | Content |
| --- | --- |
| `src/routes/` | One small file per page that mounts a view. |
| `src/lib/components/` | Shared components that know nothing about any view (R1). |
| `src/lib/state/` | Shared behavior: loading, selecting, and editing. |
| `src/lib/api/` | The types and interfaces that views call (R2), and the client that connects them to Vessel. |
| `src/lib/nexus/` | The Nexus views, with one folder each. |
| `mocks/` | The mock API and its sample data (R4). |
| `tests/` | Unit and UI tests. |

The root layout passes the API to every view through Svelte’s context. It is the only app file that may import `mocks/`, and a test enforces this rule (R2, R3). Altar talks to Vessel by default. During development, `?mock=` in the address selects the mock API instead (R4). A build ignores it, because sample data on a security screen would look real.

The API also names the views that the server cannot serve yet. Navigation shows them as unavailable.

Page addresses are shorter than API addresses. The Paths view opens at `/nexus/paths`, while Vessel answers at `/nexus/sandbox/paths`, so the two cannot clash on one server.

### Edits

An edit works on its own copy of the value and changes nothing until it is saved (R5). In Nexus, one dialog stages or saves every edit and explains which of the two happens. [Saving changes](../altar/nexus/index.md#saving-changes)

Rules that give early feedback in a dialog are plain functions beside the view, and the mock API uses the same functions when it saves. Vessel makes its own checks.

### Permissions

Until Vessel has user accounts, Altar asks for the [operator token](../altar/nexus/index.md#sandbox-api) and keeps it until the browser tab closes. The API names the signed-in user and what that user may do. A view asks `can(user, permission)` before it shows an action, and a navigation item names the permission it needs. Hiding an action only spares the user a refusal, because Vessel checks every request. [Where Nexus checks them](../altar/nexus/access/sigils.md#where-nexus-checks-them)

### Tests

**Vitest** runs the tests, and **Testing Library** finds controls by the name a user would see, which also covers the names in R6. UI tests act on a whole view with the mock API. [Testing](04-testing.md)

The mock API also starts in less common states, such as a writable Codex, a failed save, or another signed-in user. `mocks/scenarios.ts` lists them, tests open them by name, and the browser opens them with `?mock=` in the address.

The tests run in jsdom, which has no layout and no modal dialogs. Focus inside a dialog, Escape, and narrow windows need a check in a real browser.

### API types

`openapi-typescript` generates `openapi.d.ts` from Vessel’s schema. It needs TypeScript 5 while SvelteKit 3 needs TypeScript 6, so it has its own workspace in `tools/openapi`.
