"""Load LychD settings and validate changes before replacing the user's TOML file."""

from pathlib import Path
from typing import Annotated, Self, override

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    TomlConfigSettingsSource,
)

from lychd.config.constants import DEFAULT_SERVER_HOST
from lychd.config.execution import ExecutionSettings
from lychd.config.server import ServerSettings
from lychd.config.toml import staged_toml
from lychd.config.unique import HOST_PORT, validate_unique_fields
from lychd.system.constants import PATH_LYCHD_TOML
from lychd.system.paths import get_config_path


def _models_mount(values: dict[str, object]) -> list[str]:
    """Build the default read-only models mount.

    Args:
        values (dict[str, object]): Validated settings containing the `models_dir` entry.

    Returns:
        list[str]: One read-only mount mapping the local directory to `/models`.
    """
    return [f"{values['models_dir']}:/models:ro"]


class LychdSettings(BaseModel):
    """Local model storage and operator-selected workspace mounts."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    models_dir: Path = Field(
        default_factory=lambda: Path.home() / "models", description="Host directory containing local model files."
    )
    default_soulstone_mounts: list[str] = Field(
        default_factory=_models_mount,
        description="Mount specifications for Soulstones. Defaults to mounting models_dir read-only at /models.",
    )
    library_sources: list[Path] = Field(
        default_factory=list, description="Host directories designated for read-only access."
    )
    work_sources: list[Path] = Field(
        default_factory=list, description="Host directories designated for read-write access."
    )
    alliances: list[list[str]] = Field(
        default_factory=list,
        description="Each list names allied covens whose Soulstone groups may run together.",
    )


class ViteSettings(BaseModel):
    """Frontend development listener and static asset location."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    dev_mode: bool = Field(default=False, description="Serve the frontend through the Vite development server.")
    use_server_lifespan: bool = Field(
        default=True,
        description="Whether application startup and shutdown also manage the Vite development server.",
    )
    host: str = Field(
        default=DEFAULT_SERVER_HOST, min_length=1, description="Address the Vite development server listens on."
    )
    port: Annotated[int, HOST_PORT] = Field(
        default=5173, ge=1, le=65535, description="TCP port of the Vite development server."
    )
    hot_reload: bool = Field(default=True, description="Replace changed frontend modules without a full page reload.")
    asset_url: str = Field(
        default="/static/",
        min_length=1,
        description="URL prefix for frontend assets. A path beginning with a single slash selects local serving.",
    )

    @property
    def set_static_files(self) -> bool:
        """Check whether to serve assets locally.

        Returns:
            bool: True if the asset URL starts with `/` but not `//`.
        """
        return self.asset_url.startswith("/") and not self.asset_url.startswith("//")


class SettingsDocument(BaseModel):
    """Validate the root TOML tables of lychd.toml without consulting the filesystem or environment."""

    model_config = ConfigDict(hide_input_in_errors=True)

    server: ServerSettings = Field(default_factory=ServerSettings)
    lychd: LychdSettings = Field(default_factory=LychdSettings)
    execution: ExecutionSettings = Field(default_factory=ExecutionSettings)
    vite: ViteSettings = Field(default_factory=ViteSettings)

    @model_validator(mode="after")
    def check_uniqueness(self) -> Self:
        """Check the marked fields across all settings tables.

        Returns:
            Self: The validated settings.

        Raises:
            ValueError: Two fields claim the same value in a uniqueness group.
        """
        validate_unique_fields({PATH_LYCHD_TOML.name: self})
        return self


class Settings(SettingsDocument, BaseSettings):
    """Load defaults, lychd.toml and nested environment overrides such as SERVER__PORT."""

    model_config = SettingsConfigDict(env_nested_delimiter="__", extra="ignore", hide_input_in_errors=True)

    @classmethod
    @override
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """Insert the user TOML file into the settings source order.

        Args:
            settings_cls (type[BaseSettings]): Settings class for which to read the TOML file.
            init_settings (PydanticBaseSettingsSource): Explicit constructor values.
            env_settings (PydanticBaseSettingsSource): Values from the process environment.
            dotenv_settings (PydanticBaseSettingsSource): Values from the configured dotenv source.
            file_secret_settings (PydanticBaseSettingsSource): Values from the configured secrets directory.

        Returns:
            tuple[PydanticBaseSettingsSource, ...]: Sources in descending precedence, with TOML
                after dotenv and before file secrets.

        Raises:
            pydantic.ValidationError: The stored TOML declarations fail validation.
        """
        toml_source = TomlConfigSettingsSource(
            settings_cls, toml_file=settings_cls.model_config.get("toml_file") or get_config_path()
        )
        # A process-local override must not hide a conflict in the shared file.
        if toml_source.toml_data:
            SettingsDocument.model_validate(toml_source.toml_data)
        return (
            init_settings,
            env_settings,
            dotenv_settings,
            toml_source,
            file_secret_settings,
        )


def get_settings() -> Settings:
    """Load settings for the current process and user.

    Returns:
        Settings: Validated settings with defaults for missing values.

    Raises:
        OSError: The settings file cannot be read.
        tomllib.TOMLDecodeError: The settings file has invalid TOML.
        pydantic.ValidationError: A loaded setting fails validation.
    """
    return Settings()


def save_settings(toml_text: str) -> None:
    """Validate and atomically replace the user's lychd.toml, preserving the supplied text.

    Args:
        toml_text (str): Complete UTF-8 TOML document, including comments and omitted defaults.

    Raises:
        OSError: The configuration directory or file cannot be created or replaced.
        tomllib.TOMLDecodeError: The supplied text contains invalid TOML.
        pydantic.ValidationError: The document or its effective settings fail validation.
    """
    # TODO(#26): Restrict active-file replacement to ReactorUpdater when it installs an approved revision (ADR 12).
    with staged_toml(get_config_path(), toml_text) as staged:

        class CandidateSettings(Settings):
            """Load the proposed file with the same overrides as the running application."""

            model_config = SettingsConfigDict(toml_file=staged)

        CandidateSettings()
