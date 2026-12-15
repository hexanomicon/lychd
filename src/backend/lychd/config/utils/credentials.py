"""Read explicit, file-backed credentials for the services that use them."""

from pathlib import Path


def read_credential_file(path: Path) -> str:
    """Read a nonempty UTF-8 credential from an absolute file path.

    Args:
        path (Path): File provisioned for this service by the operator or launcher.

    Returns:
        str: Credential contents with trailing line endings removed.

    Raises:
        OSError: The configured credential is missing or unreadable.
        ValueError: The path is relative or the file contains empty or invalid text.
    """
    if not path.is_absolute():
        message = f"Credential file path must be absolute: {path}"
        raise ValueError(message)
    if not path.is_file():
        message = f"Credential file is missing or is not a regular file: {path}"
        raise OSError(message)
    try:
        value = path.read_bytes().decode("utf-8").rstrip("\r\n")
    except UnicodeError:
        message = f"Credential file must contain UTF-8 text: {path}"
        raise ValueError(message) from None
    if not value:
        message = f"Credential file is empty: {path}"
        raise ValueError(message)
    return value
