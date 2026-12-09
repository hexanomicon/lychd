---
title: Philosophy
description: The development practices behind xDDD in LychD.
icon: material/feather
---

# :material-feather: Philosophy

> _Take the useful and discard the useless._

!!! summary "Introduction"
    Reject the dogma and instead forge a middle path. LychD takes what works from several development methods and cranks the dial to 11.

## Requirements

1. **Simple is better than complex** — start with the smallest design that meets the contract.
2. **Complex is better than complicated** — use modules with clear responsibilities when the design grows.
3. **Domain Isolation** — each domain owns its rules and contracts and stays independent of infrastructure.
4. **Documentation focus** — state the expected behavior and acceptance criteria in the relevant documentation. The code owns the implementation details.
5. **Plan ahead** — research the problem and write down the intended behavior before committing to a design.
6. **Stay adaptable** — extensions must be able to add capabilities without rewriting the core.
7. **Destroy & Purge** — delete what holds the work back and start again when needed.
8. **No slop** — all code and published text require human review.

## Decision

LychD practices **eXtreme Documentation Driven Development (xDDD)**. Everything starts and ends with documentation. The method draws selectively on the practices below.

When researching a design under R5, start with the relevant projects in [References](../references/index.md). The [assimilation targets](../references/assimilation-targets.md) record open design questions. Read the upstream code and tests for the pattern in question and adapt the parts that fit LychD's feature contract and domain boundaries.

Stable extension interfaces satisfy R6. The pull request process in `CONTRIBUTING.md` applies R8 before merge.

### Extreme Programming (XP)

_Travel light, but fast._

**Simplicity** starts with R1 and applies R2 only when a concrete requirement calls for the design to grow. **Courage** applies R7 regardless of the effort already spent.

- **Respect** — Use the framework’s built-in tools for problems it already solves.

### Domain-Driven Design (DDD)

- **Shared vocabulary** — Domain terms live in the [Lexicon](../lexicon/index.md).

**Hexagonal architecture** meets R3 through ports that define the domain boundary and adapters that connect it to infrastructure.

### Test-Driven Development (TDD)

- **Test first** — A failing test shows what the code should do. The implementation makes it pass.
- **Exploration** — A prototype can come first. Tests cover the agreed behavior before the final commit.

### Specification-driven development (SDD)

The feature contract ties R4 and R5 to the checks used to mark a feature complete.

- **Consistency** — A behavior change requires updates to the docs, tests, and dependent code.
- **Evidence** — Tests or a reproducible check confirm that the feature works as documented before it is marked complete.

### Agile

- **Small increments** — Feedback from each increment guides what comes next.
- **Flow** — A steady pace takes priority over fixed sprint boundaries.

### Waterfall

Under R5, expensive or hard-to-reverse decisions start with a written proposal that explains the consequences.

- **Review** — Peers review the proposal before the team commits to the design.
