## Progressive Context Loading (PCL)

Start at the [docs navigation](docs/.nav.yml) and use each page's YAML `description` to decide
what to open, with `title` as a fallback.
Scan titles and descriptions together when the relevant branch is small.
For large or deep branches, inspect one level per pass and descend only into the relevant parts.

Linux example for one directory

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
Before editing, read the rules on the relevant page, starting with
[Documentation](docs/covenants/02-documentation.md#rules) for docs or navigation changes.

## Additional Sources

- Read [README.md](README.md) for project context and run `make help` for commands.
- Follow [CONTRIBUTING.md](CONTRIBUTING.md) for contribution rules.
- Find upstream repositories in [References](docs/references/index.md) and check local copies first.

## Local Material

Clone or update the reference repositories you need in `~/Documents/References` (`%USERPROFILE%\Documents\References` on Windows).
