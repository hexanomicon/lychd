## Progressive Context Loading (PCL)

Start at the [docs navigation](docs/.nav.yml). For a file, read its YAML `description` to decide
whether to open it. For a directory, read the `description` in its `index.md` to decide whether
to descend into it. Use `title` as a fallback when a description is missing.
Scan titles and descriptions together when the relevant branch is small.
For large or deep branches, inspect one level per pass and descend only into the relevant parts.
See [Documentation](docs/covenants/02-documentation.md#progressive-context-loading-pcl) for how to write navigation metadata.

Before writing or changing code, read the [Quality requirements](docs/covenants/03-quality.md#requirements).
Before writing or changing docs or navigation, read the [Documentation requirements](docs/covenants/02-documentation.md#requirements).

Linux example for one directory with single-line metadata. Read the full YAML value when a description spans multiple lines.

```sh
awk '
  FNR == 1 { header = /^---$/; next }
  /^---$/ { header = 0 }
  header && /^(title|description): / { print FILENAME ": " $0 }
' docs/references/*.md
```

## Evidence and Edits

Follow the selected pages to the relevant source and tests.
Find evidence for every claim about the project and explicitly flag anything you cannot verify.

## Additional Sources

- Read [README.md](README.md) for project context and run `make help` for commands.
- Follow [CONTRIBUTING.md](CONTRIBUTING.md) for contribution rules.
- Find upstream repositories in [References](docs/references/index.md) and check local copies first.

## Local Material

Clone or update the reference repositories you need in `~/Documents/References` (`%USERPROFILE%\Documents\References` on Windows).
