---
title: Covenants
description: How to write LychD’s architecture decision records.
icon: material/pillar
---

# :material-pillar: Architecture Decision Records - Covenants

> _The Word binds so that the Will can raise._

!!! summary "Introduction"
    A Covenant records why an architectural decision was made and what must still hold when the design changes.

## How to write

### Introduction

Put an italicized motto immediately after the title. Follow it with an admonition titled **Introduction** that gives only the problem and scope.

### Requirements

The **Requirements** section comes before **Decision**. A numbered Markdown list states the constraints the design must satisfy. Each item starts with a **bold label**, a dash, and the requirement. Longer items can include paragraphs or nested lists.

### Decision

Every Covenant has a **Decision** section that records the chosen design and its practical effects. The prose cites requirements by number, such as R1 and R2, and explains how the design satisfies each one. The full wording of each requirement belongs under **Requirements**. Subheadings can give individual choices, migrations, or compatibility changes room for detail.
