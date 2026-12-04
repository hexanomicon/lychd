"""Define the server, web, logging, worker, and frontend settings schemas."""

from typing import Literal

from litestar.data_extractors import RequestExtractorField, ResponseExtractorField
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

from lychd.config.constants import APP_NAME, DEFAULT_SERVER_HOST, DEFAULT_SERVER_PORT
from lychd.config.db import DatabaseSettings


class WebSettings(BaseModel):
    name: str = Field(default=APP_NAME, min_length=1)
    debug: bool = False
    image: str = "ghcr.io/hexanomicon/lychd:latest"
    url: str = "http://localhost:8000"
    allowed_cors_origins: list[str] = Field(default_factory=list)
    secret_key_secret: str = "lychd_app_secret_key"  # noqa: S105 - Podman secret name.
    secret_key: SecretStr | None = Field(default=None, min_length=1, exclude=True, repr=False)
    csrf_cookie_name: str = "csrftoken"
    csrf_cookie_secure: bool = False


class ViteSettings(BaseModel):
    """Frontend development listener and static asset location."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    dev_mode: bool = False
    use_server_lifespan: bool = True
    host: str = Field(default=DEFAULT_SERVER_HOST, min_length=1)
    port: int = Field(default=5173, ge=1, le=65535)
    hot_reload: bool = True
    asset_url: str = Field(default="/static/", min_length=1)

    @property
    def set_static_files(self) -> bool:
        """Check whether to serve assets locally.

        Returns:
            True for a root-relative asset URL on this host.
        """
        return self.asset_url.startswith("/") and not self.asset_url.startswith("//")


class LoggingSettings(BaseModel):
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    json_format: bool | None = None
    request_fields: list[RequestExtractorField] = Field(
        default_factory=lambda: ["path", "method", "query", "path_params"],
    )
    response_fields: list[ResponseExtractorField] = Field(default_factory=lambda: ["status_code"])
    sqlalchemy_level: int = 30
    saq_level: int = 30
    granian_level: int = 30
    pydantic_ai_level: int = 10


class ServerJobsSettings(BaseModel):
    admin_ui_enabled: bool = False
    admin_ui_path: str = "/saq"
    interactive_concurrency: int = Field(default=2, ge=1, le=128)
    background_concurrency: int = Field(default=4, ge=1, le=128)

    @field_validator("admin_ui_path")
    @classmethod
    def validate_admin_ui_path(cls, value: str) -> str:
        """Normalize the admin UI mount path.

        Args:
            value: Root-relative mount path from the job settings.

        Returns:
            The path without trailing slashes, retaining the root slash for `/`.

        Raises:
            ValueError: The path does not start with a slash.
        """
        if not value.startswith("/"):
            message = "server.jobs.admin_ui_path must start with '/'"
            raise ValueError(message)
        return value.rstrip("/") or "/"


class SaqSettings(BaseModel):
    """The worker settings from May's [saq] table."""

    processes: int = Field(default=4, ge=1)
    web_enabled: bool = True
    concurrency: int = Field(default=10, ge=1)
    use_server_lifespan: bool = True


class ServerSettings(BaseModel):
    host: str = Field(default=DEFAULT_SERVER_HOST, min_length=1)
    port: int = Field(default=DEFAULT_SERVER_PORT, ge=1, le=65535)
    reload: bool = False
    workers: int = Field(default=1, ge=1)
    keep_alive: int = Field(default=65, ge=0)
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    web: WebSettings = Field(default_factory=WebSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    jobs: ServerJobsSettings = Field(default_factory=ServerJobsSettings)
