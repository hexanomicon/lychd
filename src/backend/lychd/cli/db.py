"""Define ``lychd db``, the commands that change the database schema."""

from __future__ import annotations

import click


@click.group("db", help="Database commands for the table owner.")
def db_group() -> None:
    """Group the database commands."""


@db_group.command("prepare")
def prepare() -> None:
    """Apply the migrations as the table owner and print the revision.

    This is the only command that changes the schema. Vessel never runs it on start. It reads the owner's
    password from the secret file named by `server.database.password_secret`.

    Raises:
        click.ClickException: The password file is unusable, or the database cannot be reached or migrated.
    """
    from sqlalchemy.exc import SQLAlchemyError

    from lychd.config.secret_files import SecretFileError
    from lychd.config.settings import get_settings
    from lychd.db.prepare import prepare_database

    try:
        revision = prepare_database(get_settings().server.database)
    except SecretFileError as error:
        raise click.ClickException(str(error)) from None
    except (OSError, SQLAlchemyError) as error:
        reason = type(getattr(error, "orig", None) or error).__name__
        msg = (
            f"The migration failed ({reason}). Check that PostgreSQL is running and that the owner role "
            "and its password file are right."
        )
        raise click.ClickException(msg) from None
    click.echo(f"The database is at revision {revision}.")
