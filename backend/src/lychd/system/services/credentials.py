"""The database password, kept in LYCHD_HOME/secrets."""

from __future__ import annotations

import os
import secrets

from lychd.config.settings import Paths


def pg_password(p: Paths) -> str:
    """Return the database password, creating it (readable only by this user) on first use."""
    f = p.pg_password_file
    if f.exists():
        return f.read_text().strip()
    f.parent.mkdir(parents=True, exist_ok=True)
    value = secrets.token_urlsafe(32)
    fd = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as fh:
        fh.write(value)
    return value
