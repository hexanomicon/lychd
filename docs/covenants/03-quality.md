---
title: Quality
description: Progressive Context Loading (PCL) in Python code, module and function docstrings, and tools for verifying changes.
icon: material/check-all
---

# :material-check-all: Quality

> _Quality over quantity._

!!! summary "Introduction"
    A bug report starts with a symptom, and a feature request starts with a goal. In both cases, the relevant code may span several Python modules. This Covenant defines how to find it and how it should look.

## Requirements

- **Module overview** — start every module with a docstring that explains its responsibility and identifies its main entry points where applicable.
- **Function documentation** — every function and method has a docstring that explains what it does, what each input means, and what it returns or yields. Document side effects and exceptions that affect its use.
- **Consistent format** — use the same docstring structure for public and internal code so readers and agents can find the same information at each step.
- **Typing** — annotate function and method parameters and return types. Code must pass strict type checking.
- **Modern features** — use the newest language and tooling features that work across the project’s supported versions.
- **Reproducible checks** — keep tool configuration and dependency versions in the repository so the same checks can be run on another machine.

## Decision

### Docstrings

Use **Google-style docstrings**. Start with a short summary and describe behavior and side effects in the prose. Include the sections that apply.

- `Args` — inputs.
- `Returns` — returned values.
- `Yields` — yielded values.
- `Raises` — exceptions and when they occur.

### Tools

- **uv** — manages the Python environment and locked dependencies in `uv.lock`.
- **Ruff** — lints and formats Python code.
- **BasedPyright** — performs strict type checking.
- **codespell** — checks spelling in code and docs.

The Makefile provides shared commands. `make lint` applies fixes and formatting.

### Progressive Context Loading (PCL)

For a Python package directory, start with the docstring in its `__init__.py`. Use it to decide whether to inspect the package further and which module to open first.

- `inspect.getdoc(module)` — read the module overview and find the relevant entry point.
- `inspect.signature(function)` — check the function’s parameters and any return type annotation.
- `inspect.getdoc(function)` — read what the function does and what its inputs and outputs mean.

Open the implementation when more detail is needed.
