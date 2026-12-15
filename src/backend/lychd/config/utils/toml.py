"""Use staged_toml to validate a proposed TOML file before publishing it atomically."""

from collections.abc import Generator
from contextlib import ExitStack, contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile


# TODO(#18): Render settings and Rune models to TOML with field descriptions and defaults.
# Bind should check Unique fields across all declarations before publishing generated files.
@contextmanager
def staged_toml(target: Path, toml_text: str) -> Generator[Path]:
    """Stage UTF-8 TOML and replace the target when the caller's block succeeds.

    Args:
        target (Path): Destination file. Missing parent directories are created.
        toml_text (str): Complete document to write verbatim.

    Yields:
        Path: Closed temporary file beside the target, available for validation.

    Raises:
        OSError: The directory, temporary file, or destination cannot be written.
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    with ExitStack() as cleanup:
        with NamedTemporaryFile(dir=target.parent, prefix=f".{target.name}.", delete=False) as temporary:
            staged = Path(temporary.name)
            cleanup.callback(staged.unlink, missing_ok=True)
            temporary.write(toml_text.encode("utf-8"))

        yield staged
        staged.replace(target)
