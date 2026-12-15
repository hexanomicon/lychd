"""Load LychD settings and validate changes before replacing the user's TOML file."""

import tomllib
from pathlib import Path
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from lychd.config.components.sandbox import ExecutionSettings, MountSettings
from lychd.config.components.server import ServerSettings
from lychd.config.components.vite import ViteSettings
from lychd.config.utils.toml import staged_toml
from lychd.config.utils.unique import validate_unique_fields
from lychd.system.paths import get_config_path


class Settings(BaseModel):
    """Validate settings from the Codex TOML document and model defaults."""

    model_config = ConfigDict(extra="ignore", hide_input_in_errors=True)

    server: ServerSettings = Field(default_factory=ServerSettings)
    mounts: MountSettings = Field(default_factory=MountSettings, alias="lychd")
    execution: ExecutionSettings = Field(default_factory=ExecutionSettings)
    vite: ViteSettings = Field(default_factory=ViteSettings)

    @model_validator(mode="after")
    def check_uniqueness(self) -> Self:
        """Check the marked fields across the effective settings.

        Returns:
            Self: The validated settings.

        Raises:
            ValueError: Two fields claim the same value in a uniqueness group.
        """
        validate_unique_fields(self)
        return self


def get_settings(*, codex: Path | None = None) -> Settings:
    """Load lychd.toml from the selected deployment or the user's default Codex.

    Args:
        codex (Path | None): The deployment's absolute Codex root. None discovers the user's default.

    Returns:
        Settings: Validated settings. An absent user-default file yields model defaults.

    Raises:
        FileNotFoundError: The explicitly selected Codex has no settings file.
        OSError: The settings file cannot be read.
        tomllib.TOMLDecodeError: The settings file has invalid TOML.
        pydantic.ValidationError: A loaded setting fails validation.
        ValueError: The selected Codex path is relative.
    """
    try:
        return _read_settings(get_config_path(codex))
    except FileNotFoundError:
        if codex is not None:
            raise
        return Settings()


def save_settings(toml_text: str, *, codex: Path | None = None) -> None:
    """Validate and atomically replace the user's lychd.toml, preserving the supplied text.

    Args:
        toml_text (str): Complete UTF-8 TOML document, including comments and omitted defaults.
        codex (Path | None): The deployment's absolute Codex root. None discovers the user's default.

    Raises:
        OSError: The configuration directory or file cannot be created or replaced.
        tomllib.TOMLDecodeError: The supplied text contains invalid TOML.
        pydantic.ValidationError: The staged settings fail validation.
        ValueError: The selected Codex path is relative.
    """
    # TODO(#26): Restrict active-file replacement to ReactorUpdater when it installs an approved revision (ADR 12).
    with staged_toml(get_config_path(codex), toml_text) as staged:
        _read_settings(staged)


def _read_settings(path: Path) -> Settings:
    """Validate the settings in one TOML file.

    Args:
        path (Path): File containing the complete settings document.

    Returns:
        Settings: Settings read from the document with model defaults applied.

    Raises:
        OSError: The file cannot be read.
        tomllib.TOMLDecodeError: The file has invalid TOML syntax.
        pydantic.ValidationError: The loaded settings fail validation.
    """
    with path.open("rb") as document:
        return Settings.model_validate(tomllib.load(document))
