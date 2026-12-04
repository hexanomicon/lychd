---
title: Documentation
description: How Hexanomicon pages are organized and built with Zensical. Covers page titles, YAML descriptions, and Progressive Context Loading.
icon: material/book-cog-outline
---

# :material-book-cog-outline: Documentation

> _A good map shows where it leads._

!!! summary "Introduction"
    The Hexanomicon is the project manual infused with lore. It guides readers from an overview to the details needed to understand, build, or run LychD.

## Requirements

- **Versioned with the code** — documentation lives in the same repository and can be reviewed alongside the changes it describes.
- **One-word titles** — use a single word unless it would be ambiguous. A page’s `title` also serves as its label in navigation.
- **Unique icons** — give every page an icon that reflects its subject. Each icon belongs only to a single page.
- **Page tree** — group related pages under a common section and nest related sections as needed.
- **Section indexes** — add an `index.md` when creating a section directory. Introduce the section and summarize what it covers. Navigation provides the page list.
- **Findable pages** — readers and agents must be able to choose the right page from its title and description before reading its body.
- **One home per topic** — give each page a clear purpose. Link to the page that owns a topic instead of repeating its details.
- **Code snippets** — when code helps explain the topic, use a Zensical snippet to include the relevant excerpt directly from its source file.
- **Lore for immersion and recall** — use lore to help readers remember what concepts mean and what they do. Build a mythical narrative.
- **Defined lore terms** — define every LychD lore term in the [Lexicon](../lexicon/index.md).
- **Technical clarity** — keep technical terms, commands, schemas, logs, and recovery steps unambiguous.
- **Opening motto** — every page has one motto immediately after its title, formatted as an italicized blockquote.
- **Admonitions** — use them for introductions, warnings, and important notes.
- **Collapsible details** — use them for supporting material that can be read separately.
- **Verified changes** — check affected links and run a strict documentation build after docs or navigation changes.

## Decision

Use **Zensical** to render the Markdown in `docs/`. It builds the Hexanomicon from the repository and provides a local preview. `zensical.toml` configures the theme and Markdown extensions. Use `.nav.yml` files with Awesome Nav to group and order pages. Set each page’s title in its YAML front matter.

### Progressive Context Loading (PCL)

Start at `docs/.nav.yml` and inspect one level at a time. For a file, read its YAML `description` to decide whether to open the page. For a directory, read the `description` in its `index.md` to decide whether to descend into it. If the description is missing, use the title.

Write descriptions for discovery. Name what the page covers and the questions it answers so a reader or language model can decide whether to open it. Use several sentences when they help distinguish it from nearby pages. The introduction gives the main point after the page is opened.
