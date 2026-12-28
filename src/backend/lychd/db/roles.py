"""Name the database roles and secret files that bind and the Vessel image agree on."""

from __future__ import annotations

from typing import Final

OWNER_ROLE: Final = "lychd_owner"
RUNTIME_ROLE: Final = "lychd_runtime"
OWNER_PASSWORD_SECRET: Final = "lychd_db_owner_password"  # noqa: S105 - The name of a secret file, not a password.
RUNTIME_PASSWORD_SECRET: Final = "lychd_db_runtime_password"  # noqa: S105 - The name of a secret file, not a password.
APP_KEY_SECRET: Final = "lychd_app_secret_key"  # noqa: S105 - The name of a secret file, not a secret.
