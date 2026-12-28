"""Shared application name and default server listener."""

from typing import Final

APP_NAME: Final = "lychd"
DEFAULT_SERVER_HOST: Final = "127.0.0.1"
DEFAULT_SERVER_PORT: Final = 7134
VESSEL_ALIAS: Final = "vessel"
POSTGRES_ALIAS: Final = "postgres"
# Names on the container network that a Soulstone cannot take.
RESERVED_ALIASES: Final = frozenset({VESSEL_ALIAS, POSTGRES_ALIAS})
