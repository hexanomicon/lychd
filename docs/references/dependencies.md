---
title: Dependencies
icon: material/package-down
---

Python dependencies are declared in `pyproject.toml`. Their resolved versions are recorded in `uv.lock`.

## [Litestar](https://github.com/litestar-org/litestar) - App composition

The `server` extra includes Litestar. Use its application guide for routing and lifecycle configuration. [Application guide](https://github.com/litestar-org/litestar/blob/19a0ae481a604c3a00ec75c6bb85af1146623ca8/docs/usage/applications.rst)

## [Pydantic AI](https://github.com/pydantic/pydantic-ai) - Typed agent graphs

The `server` extra includes `pydantic-ai-slim`. Use the upstream graph guide to study typed state and graph execution. [Graph guide](https://github.com/pydantic/pydantic-ai/blob/4c59b6053b98d37645f51296def5861ddb267a69/docs/graph.md)

## [Zensical Docs](https://github.com/zensical/docs) - Docs navigation

The `docs` group includes Zensical. Its documentation checkout is the reference for navigation and section indexes. [Navigation guide](https://github.com/zensical/docs/blob/c99cd836e39c6d401491b495a53e14c5ff84da7f/docs/setup/navigation.md)
