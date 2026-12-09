"""Define the settings for the [server] table and its web, logging, and jobs sections."""

from typing import Annotated, Literal

from litestar.data_extractors import RequestExtractorField, ResponseExtractorField
from pydantic import BaseModel, Field, SecretStr

from lychd.config.constants import APP_NAME, DEFAULT_SERVER_HOST, DEFAULT_SERVER_PORT
from lychd.config.db import DatabaseSettings
from lychd.config.jobs import ServerJobsSettings
from lychd.config.unique import HOST_PORT


class WebSettings(BaseModel):
    """Web application metadata, CORS origins, and CSRF options."""

    name: str = Field(default=APP_NAME, min_length=1, description="Application name shown as the OpenAPI title.")
    debug: bool = False
    image: str = Field(
        default="ghcr.io/hexanomicon/lychd:latest",
        description="Container image reference for Vessel.",
    )
    url: str = "http://localhost:8000"
    allowed_cors_origins: list[str] = Field(default_factory=list)
    secret_key_secret: str = Field(
        default="lychd_app_secret_key",
        description="Name of the Podman secret that holds the application key.",
    )
    secret_key: SecretStr | None = Field(
        default=None,
        min_length=1,
        exclude=True,
        repr=False,
        description="Signing key for CSRF tokens. The application enables CSRF when the key is set.",
    )
    csrf_cookie_name: str = "csrftoken"
    csrf_cookie_secure: bool = Field(default=False, description="Require HTTPS when browsers send the CSRF cookie.")
    nexus_read_token: SecretStr | None = Field(
        default=None,
        min_length=1,
        exclude=True,
        repr=False,
        description="Operator bearer token for reading files under the configured workspace roots. Omission disables access.",
    )
    nexus_operator_token: SecretStr | None = Field(
        default=None,
        min_length=1,
        exclude=True,
        repr=False,
        description="Operator bearer token for Nexus sandbox settings and directory selection. Omission disables access.",
    )


class LoggingSettings(BaseModel):
    """Log levels, output format, and fields extracted from requests and responses."""

    level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    json_format: bool | None = Field(
        default=None,
        description="True emits JSON and false emits console text. Omission selects console text if either output stream is a terminal.",
    )
    request_fields: list[RequestExtractorField] = Field(
        default_factory=lambda: ["path", "method", "query", "path_params"],
    )
    response_fields: list[ResponseExtractorField] = Field(default_factory=lambda: ["status_code"])
    sqlalchemy_level: int = Field(
        default=30,
        description="Numeric Python log level for SQLAlchemy. The engine logger uses INFO or a less verbose level.",
    )
    queues_level: int = 30
    granian_level: int = 30
    pydantic_ai_level: int = 10


class ServerSettings(BaseModel):
    """Server listener, worker process options, and application component settings."""

    host: str = Field(default=DEFAULT_SERVER_HOST, min_length=1)
    port: Annotated[int, HOST_PORT] = Field(default=DEFAULT_SERVER_PORT, ge=1, le=65535)
    reload: bool = False
    workers: int = Field(default=1, ge=1)
    keep_alive: int = Field(default=65, ge=0)
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    web: WebSettings = Field(default_factory=WebSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    jobs: ServerJobsSettings = Field(default_factory=ServerJobsSettings)
