---
title: Testing
description: Acceptance criteria, test layout, and running the backend suite with pytest.
icon: material/shield-check-outline
---

# :material-shield-check-outline: Testing

> _Trust, but verify._

!!! summary "Introduction"
    A requirement describes what a feature should do. Acceptance criteria describe what success looks like in a concrete case. Tests check whether that result actually happens.

## Requirements

1. **Acceptance criteria** — explore normal behavior and edge cases. For each case that matters, describe the starting conditions, the action, and the expected result.
2. **Tests as guarantee of completion** — mark a feature as complete only after tests covering its acceptance criteria pass.
3. **Tests usefulness** — add a test only if it can catch a failure that the existing suite would miss.
4. **Test tiers** — classify tests by what they exercise, from an isolated component to a complete workflow.
5. **Regression tests** — capture reproducible bugs in tests when fixing them.
6. **Repeatable runs** — give tests their own data and temporary files so they can run independently.
7. **Explicit dependencies** — make it clear when a test needs a database, service, or other runtime dependency.

## Decision

LychD chose **pytest** as its Python testing framework.

### Tests

Pytest expresses R1 with setup, calls, and assertions and supplies the results for R2. A reproducer meets R5 by failing before the fix and passing after it.

Under R3 and R4, a new case uses the smallest applicable tier.

- **Unit** — check one rule or component in isolation. Mock dependencies outside the behavior under test.
- **Integration** — check that components or adapters work together. Use the real dependency when its behavior matters.
- **End-to-end** — run a complete workflow through its public interface. Use the CLI or HTTP API for backend workflows and a browser when the UI is part of the workflow.

`make test` runs the backend unit and integration tests.

- `TARGET` selects a file, directory, or test.
- `K` filters tests by name.
- `N` sets the number of parallel workers.

`make coverage` measures line and branch coverage across `src/backend/lychd`, including CLI subprocesses, and enforces the 80% minimum.

### Layout

Backend tests live under `src/backend/tests/`. Both `unit/` and `integration/` mirror the package area they cover. For example, configuration tests belong in `unit/config/` or `integration/config/`.

Each client keeps its own tests alongside its code under `src/clients/`. Product-wide end-to-end tests belong in `e2e/` at the repository root.

For R6, `tmp_path` supplies a directory per test and fixtures supply test data. Fixtures stay close to the tests that use them. Shared fixtures belong in the nearest common `conftest.py`.

For R7, fixture names identify required runtime services in test signatures. The `container` marker identifies checks that require a disposable container.
