---
title: Documentation
description: How Hexanomicon pages are organized and built with Zensical. Covers prose style, page titles, YAML descriptions, and Progressive Context Loading.
icon: material/book-cog-outline
---

# :material-book-cog-outline: Documentation

> _A good map shows where it leads._

!!! summary "Introduction"
    The Hexanomicon is the project manual infused with lore. It guides readers from an overview to the details needed to understand, build, or run LychD.

## Requirements

1. **Versioned with the code** — documentation lives in the same repository and can be reviewed alongside the changes it describes.
2. **One-word titles** — use a single word unless it would be ambiguous. A page’s `title` also serves as its label in navigation.
3. **Unique icons** — give every page an icon that reflects its subject. Each icon belongs only to a single page.
4. **Page tree** — group related pages under a common section and nest related sections as needed.
5. **Section indexes** — add an `index.md` when creating a section directory. Introduce the section and summarize what it covers. Navigation provides the page list.
6. **Findable pages** — readers and agents must be able to choose the right page from its title and description before reading its body.
7. **Brevity** — Each page has a clear purpose and includes only the detail needed for it.
8. **No duplication** — Each topic has one home. Other pages link to it for details. Headings and labels name the topic, and the text adds information.
9. **Code snippets** — when code helps explain the topic, use a Zensical snippet to include the relevant excerpt directly from its source file.
10. **Lore for immersion and recall** — use lore to help readers remember what concepts mean and what they do. Build a mythical narrative.
11. **Defined lore terms** — define every LychD lore term in the [Lexicon](../lexicon/index.md).
12. **Technical clarity** — keep technical terms, commands, schemas, logs, and recovery steps unambiguous.
13. **Third-person prose** — documentation uses the third person, identifies actors by name or role, and avoids first- and second-person pronouns.
14. **Line wrapping** — Each paragraph and list item stays on one line in the Markdown source. Editors and renderers wrap text for display. Manual line breaks belong where they carry meaning or the format requires them.
15. **Opening motto** — every page has one motto immediately after its title, formatted as an italicized blockquote.
16. **Admonitions** — use them for introductions, warnings, and important notes.
17. **Collapsible details** — use them for supporting material that can be read separately.
18. **Verified changes** — check affected links and run a strict documentation build after docs or navigation changes.

## Decision

### Build

**Zensical** builds and previews `docs/` from the project repository for R1. `zensical.toml` configures the theme and the extensions for R9, R16, and R17, including snippet path checking. `CONTRIBUTING.md` gives the build command for R18 with locked dependencies.

### Navigation

Awesome Nav reads `.nav.yml` for R4 and R5. Reviewers check the YAML front matter for R2 and R3.

Two sections may use the same page title when the pages answer different questions. Give each page its own icon and make the distinction clear in its description. If both would explain the same topic, choose its home under R8 and link there from the other section.

### Progressive Context Loading (PCL)

For R6, discovery starts at `docs/.nav.yml` and proceeds one level at a time. A file’s YAML `description` helps decide whether to open it. For a directory, the `description` in its `index.md` helps decide whether to descend into it. The title serves as a fallback when a description is missing.

Write descriptions for discovery. Name what the page covers and the questions it answers so a reader or language model can decide whether to open it. Use several sentences when they help distinguish it from nearby pages. The introduction gives the main point after the page is opened.

### Editorial review

Pull request reviewers use the page description and linked source pages for R7 and R8. They check R11 against the Lexicon, R13 and R14 in the Markdown diff, and R10, R12, and R15 on the rendered page.
