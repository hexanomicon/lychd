"""Entry point of the `lychd` command."""

from __future__ import annotations

import sys

from lychd.cli.commands import build_parser


def main(argv: list[str] | None = None) -> int:
    # Print each line as it happens, also when output goes to a file or pipe (e.g. a log).
    sys.stdout.reconfigure(line_buffering=True)  # type: ignore[union-attr]
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except KeyboardInterrupt:
        return 130
    except Exception as e:  # show a clean message for expected failures
        from lychd.domain.models.runtime import LlamaRuntimeError
        from lychd.system.services.container import ContainerError
        from lychd.system.services.download import DownloadError

        if isinstance(e, (ContainerError, DownloadError, LlamaRuntimeError)):
            print(f"Error: {e}", file=sys.stderr)
            return 1
        raise
