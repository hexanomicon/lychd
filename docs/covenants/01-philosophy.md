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

- **Simple is better than complex** — start with the smallest design that meets the contract.
- **Complex is better than complicated** — use modules with clear responsibilities when the design grows.
- **Domain Isolation** — each domain owns its rules and contracts and stays independent of infrastructure.
- **Documentation owns the contract** — state the expected behavior and acceptance criteria in the relevant documentation. The code owns the implementation details.
- **Plan ahead** — research the problem and write down the intended behavior before committing to a design.
- **Stay adaptable** — plans must leave room to change direction when new evidence challenges an assumption.
- **Destroy & Purge** — del'ete what holds the work back and start again when needed.
- **No slop** — all code and published text require human review.

## Decision

LychD practices **eXtreme Documentation Driven Development (xDDD)**. Everything starts and ends with documentation. The method draws selectively on the practices below.

### Extreme Programming (XP)

_Travel light, but fast._ Keep changes small, get feedback early, and follow framework conventions where they meet the requirements.

**The `'del'ete` Spell.** Delete code or abandon a design when it no longer serves the contract, regardless of the effort already spent.

### Domain-Driven Design (DDD)

DDD provides a shared vocabulary and boundaries for domain rules. Hexagonal architecture keeps those rules independent of frameworks, databases, and external services. Ports define the boundary, and adapters connect it to the outside world. Test domain rules on their own and verify real integrations at the adapters.

### Test-Driven Development (TDD)

When the behavior is clear, write acceptance criteria and let tests drive the implementation where practical. When the behavior is still uncertain, use a prototype to test assumptions and add tests once the contract is clear.

### Specification-driven development (SDD)

Write down what the feature should do before building it. If the behavior changes, update the docs, tests, and any code that relies on the old behavior. Mark a feature as available once tests or a reproducible check show that it works as documented.

### Agile (2Fast4U)

Work in small increments and use feedback from each one to decide what comes next. Favor a steady flow of work over fixed sprint boundaries.

### Waterfall (ThinkAhead)

For expensive or hard-to-reverse decisions, write down the proposed design and its consequences and review them with others before committing to the design.
