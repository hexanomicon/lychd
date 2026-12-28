"""Apply the migrations as the table owner. This is the job behind ``lychd db prepare``."""

from __future__ import annotations

from typing import TYPE_CHECKING

from lychd.config.secret_files import SECRETS_DIR, read_secret_file
from lychd.db.schema import MIGRATIONS_DIR, VERSION_TABLE, load_migrations

if TYPE_CHECKING:
    from pathlib import Path

    from advanced_alchemy.extensions.litestar import SQLAlchemyAsyncConfig

    from lychd.config.db import DatabaseSettings


def build_owner_config(settings: DatabaseSettings, secrets_dir: Path = SECRETS_DIR) -> SQLAlchemyAsyncConfig:
    """Build the connection of the table owner without opening it.

    The role comes from ``settings.user`` and its password from the secret file named by
    ``settings.password_secret``. Nothing else can supply the password.

    Args:
        settings (DatabaseSettings): Host, port, database name, owner role and the name of its password file.
        secrets_dir (Path): Folder that holds the mounted secret files.

    Returns:
        SQLAlchemyAsyncConfig: Configuration that runs Alembic against the shipped migrations.

    Raises:
        SecretFileError: The owner's password file is missing or unusable.
    """
    from advanced_alchemy.extensions.litestar import AlembicAsyncConfig, EngineConfig, SQLAlchemyAsyncConfig
    from sqlalchemy.engine import URL

    password = read_secret_file(settings.password_secret, secrets_dir)
    url = URL.create(
        "postgresql+asyncpg",
        username=settings.user,
        password=password,
        host=settings.host,
        port=settings.port,
        database=settings.database,
    )
    return SQLAlchemyAsyncConfig(
        connection_string=url.render_as_string(hide_password=False),
        alembic_config=AlembicAsyncConfig(
            script_config="", script_location=str(MIGRATIONS_DIR), version_table_name=VERSION_TABLE
        ),
        engine_config=EngineConfig(hide_parameters=True),
    )


def prepare_database(settings: DatabaseSettings, secrets_dir: Path = SECRETS_DIR) -> str:
    """Upgrade the database to the head revision of this release as the table owner.

    The migrations grant the runtime role its access to each table. Running this again at the head
    revision changes nothing except to repeat the read grant on the version table.

    Args:
        settings (DatabaseSettings): Host, port, database name, owner role and the name of its password file.
        secrets_dir (Path): Folder that holds the mounted secret files.

    Returns:
        str: The revision the database is at afterwards.

    Raises:
        SecretFileError: The owner's password file is missing or unusable.
    """
    from advanced_alchemy.alembic.commands import AlembicCommands

    AlembicCommands(build_owner_config(settings, secrets_dir)).upgrade("head")
    return load_migrations().head
