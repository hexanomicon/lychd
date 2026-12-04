"""Load and validate LychD settings from user TOML and the environment."""

from pathlib import Path
from typing import override

from pydantic import BaseModel, ConfigDict, Field
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    TomlConfigSettingsSource,
)

from lychd.config.server import SaqSettings, ServerSettings, ViteSettings
from lychd.system.paths import get_config_path


def _models_mount(values: dict[str, object]) -> list[str]:
    """Build the default read-only models mount.

    Args:
        values: Already validated settings containing the local models directory.

    Returns:
        A mount specification mapping that directory to `/models`.
    """
    return [f"{values['models_dir']}:/models:ro"]


class LychdSettings(BaseModel):
    """Local model storage and operator-selected workspace mounts."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    models_dir: Path = Field(default_factory=lambda: Path.home() / "models")
    default_soulstone_mounts: list[str] = Field(default_factory=_models_mount)
    library_sources: list[Path] = Field(default_factory=list)
    work_sources: list[Path] = Field(default_factory=list)
    alliances: list[list[str]] = Field(default_factory=list)


class Settings(BaseSettings):
    """Load defaults, lychd.toml and nested environment overrides such as SERVER__PORT."""

    model_config = SettingsConfigDict(env_nested_delimiter="__", extra="ignore", hide_input_in_errors=True)

    server: ServerSettings = Field(default_factory=ServerSettings)
    lychd: LychdSettings = Field(default_factory=LychdSettings)
    saq: SaqSettings = Field(default_factory=SaqSettings)
    vite: ViteSettings = Field(default_factory=ViteSettings)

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
            settings_cls: Settings class for which to read the TOML file.
            init_settings: Explicit constructor values.
            env_settings: Values from the process environment.
            dotenv_settings: Values from the configured dotenv source.
            file_secret_settings: Values from the configured secrets directory.

        Returns:
            Sources in descending precedence, with TOML above file secrets.
        """
        return (
            init_settings,
            env_settings,
            dotenv_settings,
            TomlConfigSettingsSource(settings_cls, toml_file=get_config_path()),
            file_secret_settings,
        )


def get_settings() -> Settings:
    """Load settings for the current process and user.

    Returns:
        Validated settings with defaults for missing values.

    Raises:
        OSError: The settings file cannot be read.
        tomllib.TOMLDecodeError: The settings file has invalid TOML.
        pydantic.ValidationError: A loaded setting fails validation.
    """
    return Settings()
