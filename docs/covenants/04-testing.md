---
title: Testing
description: Acceptance criteria, test layout, and running unit, integration, and end-to-end tests with pytest.
icon: material/shield-check-outline
---

# :material-shield-check-outline: Testing

> _Trust, but verify._

!!! summary "Introduction"
    A requirement describes what a feature should do. Acceptance criteria describe what success looks like in a concrete case. Tests check whether that result actually happens.

## Requirements

- **Acceptance criteria** — explore normal behavior and edge cases. For each case that matters, describe the starting conditions, the action, and the expected result.
- **Tests as guarantee of completion** — mark a feature as complete only after tests covering its acceptance criteria pass.
- **Tests usefulness** — add a test only if it can catch a failure that the existing suite would miss.
- **Test tiers** — classify tests by what they exercise, from an isolated component to a complete workflow.
- **Regression tests** — capture reproducible bugs in tests when fixing them.
- **Repeatable runs** — give tests their own data and temporary files so they can run independently.
- **Explicit dependencies** — make it clear when a test needs a database, service, or other runtime dependency.

## Decision

LychD chose **pytest** as its Python testing framework.

### Tests

Use the smallest test that verifies the acceptance criterion.

- **Unit** — check one rule or component in isolation. Mock dependencies outside the behavior under test.
- **Integration** — check that components or adapters work together. Use the real dependency when its behavior matters.
- **End-to-end** — run a complete workflow through its public interface. Use the CLI or HTTP API for backend workflows and a browser when the UI is part of the workflow.

Run the suite with `make test`.

- `TARGET` selects a file, directory, or test.
- `K` filters tests by name.
- `N` sets the number of parallel workers.

Coverage is measured separately and includes branches, with an 80% minimum in `pyproject.toml`.

### Layout

Group tests by the part of `src/lychd/` they cover. For example, tests for `src/lychd/config/settings.py` belong in `tests/config/test_settings.py`. Add directories as tests are added.

Keep integration tests with the area they cover. Use `tests/integration/` when they need shared setup or separate runs. Use `tests/e2e/` for full workflows through public interfaces.

Keep fixtures close to the tests that use them. Put shared fixtures in the nearest common `conftest.py`.
