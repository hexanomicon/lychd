"""Load and validate LychD settings from user TOML and the environment."""

from pathlib import Path
from typing import Literal, override

from pydantic import BaseModel, ConfigDict, Field, field_validator
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    TomlConfigSettingsSource,
)

from lychd.config.commands import COMMAND_CATALOG
from lychd.config.server import SaqSettings, ServerSettings, ViteSettings
from lychd.system.paths import get_config_path


def _absolute(path: Path) -> Path:
    """Expand `~` and require an absolute path.

    Args:
        path: A configured folder.

    Returns:
        The path with the user's home expanded.

    Raises:
        ValueError: The path is relative after expansion.
    """
    expanded = path.expanduser()
    if not expanded.is_absolute():
        msg = f"folder must be absolute or start with ~: {path}"
        raise ValueError(msg)
    return expanded


def _models_mount(values: dict[str, object]) -> list[str]:
    """Build the default read-only models mount.

    Args:
        values: Already validated settings containing the local models directory.

    Returns:
        A mount specification mapping that directory to `/models`.
    """
    return [f"{values['models_dir']}:/models:ro"]


class LychdSettings(BaseModel):
    """Local model storage and the folders the operator shares with the agent.

    `library_sources` are shared read-only and `work_sources` read-write, in addition to the
    LychD folders the agent always gets (see `lychd.domain.sandbox.policy`).
    """

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    models_dir: Path = Field(default_factory=lambda: Path.home() / "models")
    default_soulstone_mounts: list[str] = Field(default_factory=_models_mount)
    library_sources: list[Path] = Field(default_factory=list)
    work_sources: list[Path] = Field(default_factory=list)
    alliances: list[list[str]] = Field(default_factory=list)

    @field_validator("models_dir")
    @classmethod
    def _expand_models_dir(cls, value: Path) -> Path:
        """Expand `~` in the models folder and require it to be absolute.

        Args:
            value: The configured models folder.

        Returns:
            The absolute models folder.
        """
        return _absolute(value)

    @field_validator("library_sources", "work_sources")
    @classmethod
    def _expand_sources(cls, value: list[Path]) -> list[Path]:
        """Expand `~` in shared folders and require each to be absolute.

        Args:
            value: The configured folders.

        Returns:
            The absolute folders, in the configured order.
        """
        return [_absolute(path) for path in value]


# OS sandboxes that can run the agent's commands. Each name needs an executor in
# `lychd.domain.sandbox.executor`; "none" runs commands directly after LychD's own checks.
SandboxBackend = Literal["none"]


class ExecutionSettings(BaseModel):
    """How the agent runs commands, and which catalog commands are switched on."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    mode: Literal["native", "containerized"] = "native"
    sandbox: SandboxBackend = "none"
    timeout_seconds: int = Field(default=60, ge=1, le=3600)
    max_output_bytes: int = Field(default=64 * 1024, ge=1024, le=16 * 1024 * 1024)
    allowed_commands: list[str] = Field(default_factory=lambda: list(COMMAND_CATALOG))

    @field_validator("allowed_commands")
    @classmethod
    def _known_commands(cls, value: list[str]) -> list[str]:
        """Accept only commands from the LychD catalog.

        Args:
            value: Command names from configuration.

        Returns:
            The names without duplicates, in the configured order.

        Raises:
            ValueError: A name is not in the catalog.
        """
        unknown = [name for name in value if name not in COMMAND_CATALOG]
        if unknown:
            msg = f"not in the LychD command catalog: {', '.join(unknown)}"
            raise ValueError(msg)
        return list(dict.fromkeys(value))


class Settings(BaseSettings):
    """Load defaults, lychd.toml and nested environment overrides such as SERVER__PORT."""

    model_config = SettingsConfigDict(env_nested_delimiter="__", extra="ignore", hide_input_in_errors=True)

    server: ServerSettings = Field(default_factory=ServerSettings)
    lychd: LychdSettings = Field(default_factory=LychdSettings)
    execution: ExecutionSettings = Field(default_factory=ExecutionSettings)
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
