"""Load LychD settings and validate changes before replacing the user's TOML file.

get_settings reads the settings once. LiveSettings keeps them current while Vessel runs, and
update_sources saves a change to the operator's shared paths.
"""

import logging
import os
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from threading import Lock
from typing import Annotated, Final, Literal, Self, override

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator
from pydantic_settings import (
    BaseSettings,
    EnvSettingsSource,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    TomlConfigSettingsSource,
)

from lychd.config.constants import DEFAULT_SERVER_HOST
from lychd.config.execution import ExecutionSettings
from lychd.config.server import ServerSettings
from lychd.config.toml import edit_paths, staged_toml
from lychd.config.unique import HOST_PORT, validate_unique_fields
from lychd.system.constants import PATH_LYCHD_TOML
from lychd.system.paths import get_config_path

type CodexMode = Literal["locked", "writable"]
CODEX_MODE_VARIABLE: Final = "LYCHD_CODEX_MODE"

_LOGGER: Final = logging.getLogger(__name__)
_SAVING: Final = Lock()


def _require_absolute(path: Path) -> Path:
    """Reject a path that Podman would take for a named volume, or that depends on the current directory.

    Args:
        path (Path): Host directory from lychd.toml. A leading ~ counts as relative, because Vessel
            reads the same file in its container, where the home directory can differ.

    Returns:
        Path: The unchanged path.

    Raises:
        ValueError: The path is relative.
    """
    # Windows calls /srv/models relative because it has no drive, but Podman's Linux machine accepts it.
    if not path.is_absolute() and not PurePosixPath(path.as_posix()).is_absolute():
        message = f"{str(path)!r} must be an absolute path, such as /srv/models"
        raise ValueError(message)
    return path


def _allow_home(path: Path) -> Path:
    """Accept a path under ~ as well as an absolute one.

    Args:
        path (Path): Host directory that only bind reads, so ~ always means the operator's home.

    Returns:
        Path: The unchanged path. The deployment writer translates ~ for its service manager.

    Raises:
        ValueError: The path is relative and does not start with ~/.
    """
    return path if path.as_posix().startswith("~/") else _require_absolute(path)


type HostDirectory = Annotated[Path, AfterValidator(_require_absolute)]
"""Absolute host directory that containers may mount."""


class LychdSettings(BaseModel):
    """Local model storage and operator-selected workspace mounts."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    models_dir: Annotated[Path, AfterValidator(_allow_home)] = Field(
        default=Path("~/models"),
        description=(
            "Host directory containing local model files, as an absolute path or under ~/. "
            "Soulstones mount it read-only at /models by default."
        ),
    )
    library_sources: list[HostDirectory] = Field(
        default_factory=list,
        description="Host directories designated for read-only access, as absolute paths without ~.",
    )
    work_sources: list[HostDirectory] = Field(
        default_factory=list,
        description="Host directories designated for read-write access, as absolute paths without ~.",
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

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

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


def codex_mode() -> CodexMode:
    """Decide whether Nexus may save to the Codex.

    The choice is an environment variable, because a setting in the Codex could unlock itself.

    Returns:
        CodexMode: `writable` only if the operator asked for it and Vessel can write there.

    Raises:
        NotImplementedError: The current operating system is unsupported.
        RuntimeError: The user's home is required but cannot be resolved.
    """
    if os.environ.get(CODEX_MODE_VARIABLE) != "writable":
        return "locked"
    # Saving replaces the file, which takes write access to its folder. The first save creates the folder.
    folder = get_config_path().parent
    return "writable" if not folder.exists() or os.access(folder, os.W_OK) else "locked"


def save_settings(toml_text: str) -> None:
    """Validate and atomically replace the user's lychd.toml, preserving the supplied text.

    Args:
        toml_text (str): Complete UTF-8 TOML document, including comments and omitted defaults.

    Raises:
        OSError: The configuration directory or file cannot be created or replaced.
        tomllib.TOMLDecodeError: The supplied text contains invalid TOML.
        pydantic.ValidationError: The document or its effective settings fail validation.
    """
    with staged_toml(get_config_path(), toml_text) as staged:

        class CandidateSettings(Settings):
            """Load the proposed file with the same overrides as the running application."""

            model_config = SettingsConfigDict(toml_file=staged)

        CandidateSettings()


class CodexSaveError(Exception):
    """The Codex cannot take a change. The message explains why to the operator."""


def update_sources(change: Callable[[LychdSettings], LychdSettings]) -> None:
    """Save a change to library_sources and work_sources, and leave the rest of lychd.toml as it is.

    Args:
        change (Callable[[LychdSettings], LychdSettings]): Returns the wanted settings for the stored ones.
            Only the two lists are saved. An error it raises reaches the caller, and nothing is saved.

    Raises:
        CodexSaveError: The Codex is locked, overridden by the environment, invalid, or not writable.
    """
    if codex_mode() == "locked":
        # TODO(#26): Stage the change under shared/ for the host to apply (ADR 12).
        message = (
            f"The Codex is locked. Start Vessel with {CODEX_MODE_VARIABLE}=writable "
            "and write access to the Codex folder to save changes."
        )
        raise CodexSaveError(message)
    environment = EnvSettingsSource(Settings)().get("lychd", {})
    if not {"library_sources", "work_sources"}.isdisjoint(environment):
        message = (
            "Vessel's environment sets the shared paths and overrides lychd.toml, so a saved change has no effect."
        )
        raise CodexSaveError(message)

    # Two saves at once would each start from the same file, and the second would undo the first.
    with _SAVING:
        file = get_config_path()
        try:
            # Bytes keep the line endings.
            text = file.read_bytes().decode() if file.exists() else ""
            stored = SettingsDocument.model_validate(tomllib.loads(text)).lychd
        except (OSError, ValueError) as error:
            message = "lychd.toml is invalid or cannot be read. Correct it on the host, then try again."
            raise CodexSaveError(message) from error
        wanted = change(stored)
        edited = edit_paths(
            text, "lychd", {"library_sources": wanted.library_sources, "work_sources": wanted.work_sources}
        )
        if edited == text:
            return
        try:
            save_settings(edited)
        except (OSError, ValueError) as error:
            message = "Vessel could not save lychd.toml. The file is unchanged."
            raise CodexSaveError(message) from error


@dataclass(frozen=True, eq=False)
class LoadedSettings:
    """The shared paths from one reading of the settings, which equals only itself."""

    lychd: LychdSettings
    loaded_at: datetime


class LiveSettings:
    """Read lychd.toml again after it changes, so that a saved path or an edit by hand needs no restart."""

    def __init__(self) -> None:
        """Load the settings that Vessel starts with.

        Raises:
            OSError: The settings file cannot be read.
            tomllib.TOMLDecodeError: The settings file has invalid TOML.
            pydantic.ValidationError: A loaded setting fails validation.
        """
        self._lock = Lock()
        # Taken before the file is read, so that a change in between is noticed later.
        self._stamp = _config_stamp()
        self.startup = get_settings()
        self._loaded = LoadedSettings(self.startup.lychd, datetime.now(UTC))

    def current(self) -> LoadedSettings:
        """Return the shared paths in force.

        Returns:
            LoadedSettings: The latest valid settings. An invalid file is logged once and changes nothing.
        """
        with self._lock:
            stamp = _config_stamp()
            if stamp != self._stamp:
                self._stamp = stamp
                try:
                    self._loaded = LoadedSettings(get_settings().lychd, datetime.now(UTC))
                except (OSError, ValueError) as error:
                    _LOGGER.warning("lychd.toml changed but is not valid. The last valid settings stay. %s", error)
            return self._loaded


def _config_stamp() -> tuple[int, int, int] | None:
    """Identify the current version of lychd.toml without reading it.

    Returns:
        tuple[int, int, int] | None: File number, change time and size, or None without a file.
    """
    try:
        info = get_config_path().stat()
    except OSError:
        return None
    return info.st_ino, info.st_mtime_ns, info.st_size
