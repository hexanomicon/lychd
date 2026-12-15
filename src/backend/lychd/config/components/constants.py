"""Shared application name, listener defaults, and deployment defaults."""

from pathlib import Path
from typing import Final

APP_NAME: Final = "lychd"
DEFAULT_SERVER_HOST: Final = "127.0.0.1"
DEFAULT_SERVER_PORT: Final = 7134
DEFAULT_VESSEL_IMAGE: Final[str] = "ghcr.io/hexanomicon/lychd:latest"
DEFAULT_POSTGRES_IMAGE: Final[str] = "docker.io/pgvector/pgvector:pg19"

MIGRATIONS_DIR: Final[Path] = Path(__file__).resolve().parents[2] / "db" / "migrations"
