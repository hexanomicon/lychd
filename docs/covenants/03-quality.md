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

1. **Module overview** — start every module with a docstring that explains its responsibility and identifies its main entry points where applicable.
2. **Function documentation** — every function and method has a docstring that explains what it does, what each input means, and what it returns or yields. Document side effects and exceptions that affect its use.
3. **Consistent format** — use the same docstring structure for public and internal code so readers and agents can find the same information at each step.
4. **Typing** — annotate function and method parameters and return types. Code must pass strict type checking.
5. **Modern features** — use the newest language and tooling features that work across the project’s supported versions.
6. **Reproducible checks** — keep tool configuration and dependency versions in the repository so the same checks can be run on another machine.
7. **Module scope** — group related changes together. Package and module names should help a reader decide which branch of the code to open for a given task.

## Decision

For R7, give features separate modules from the outset when their inputs, outputs, and reasons to change are already distinct. Logging and database configuration, for example, each have their own module under `config/`. When a growing module becomes hard to follow, split out the functions or types that serve a distinct responsibility.

Use a package when a feature has parts that readers need to inspect or change independently. Its [package docstring](#progressive-context-loading-pcl) guides readers to the relevant module.

Place an inline `#` comment beside code whose behavior depends on a non-obvious constraint. Explain why the constraint matters.

### Docstrings

LychD uses **Google-style docstrings** for R1, R2, and R3. A one-line summary states the purpose. Further prose records side effects or usage details where needed. Each type matches the signature, including unions and generic arguments.

- `Args` — `name (Type): Description.` for each explicit parameter other than `self` and `cls`. The description states what the argument controls or which values matter.
- `Returns` — `Type: Description.` using the return annotation. A return type that includes `None` explains when `None` is returned. Functions that return only `None` omit this section.
- `Yields` — `Type: Description.` using the type of the yielded item from the iterator or generator annotation.
- `Raises` — `ExceptionType: Condition.` for exceptions that affect callers.

Sections appear only when applicable.

```python
--8<-- "src/backend/lychd/config/db.py:database-config-docstring"
```

### Tools

**BasedPyright** checks R4. **Ruff** lints and formats Python code and targets the minimum supported Python version in its syntax suggestions for R5. **codespell** checks spelling in code and docs.

For R6, **uv** manages the Python environment and installs dependencies at versions pinned in `uv.lock`. `pyproject.toml` holds the tool settings and the Makefile provides shared commands. `make lint` applies fixes and formatting.

### Progressive Context Loading (PCL)

For a Python package directory, start with the docstring in its `__init__.py`. Use it to decide whether to inspect the package further and which module to open first.

- `inspect.getdoc(module)` — read the module overview and find the relevant entry point.
- `inspect.signature(function)` — check the function’s parameters and any return type annotation.
- `inspect.getdoc(function)` — read what the function does and what its inputs and outputs mean.

Open the implementation when more detail is needed.
