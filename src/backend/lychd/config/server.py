"""Define the settings for the [server] table and its web, logging, and jobs sections."""

from typing import Annotated, Literal, cast

from litestar.data_extractors import RequestExtractorField, ResponseExtractorField
from pydantic import BaseModel, ConfigDict, Field, SecretStr, model_validator

from lychd.config.constants import APP_NAME, DEFAULT_SERVER_HOST, DEFAULT_SERVER_PORT
from lychd.config.db import DatabaseSettings
from lychd.config.jobs import ServerJobsSettings
from lychd.config.unique import HOST_PORT


class WebSettings(BaseModel):
    """Web application metadata, CORS origins, and CSRF options."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    name: str = Field(default=APP_NAME, min_length=1, description="Application name shown as the OpenAPI title.")
    debug: bool = Field(default=False, description="Show detailed error pages and enable Litestar debug mode.")
    image: str = Field(
        default="localhost/lychd:latest",
        description=(
            "Container image for Vessel, built on this machine. Podman never downloads it. "
            "lychd bind pins the build it finds, so run bind again after a rebuild."
        ),
    )
    url: str = Field(default="http://localhost:8000", description="Public base URL for links that Vessel generates.")
    allowed_cors_origins: list[str] = Field(
        default_factory=list, description="Browser origins allowed to make cross-origin requests."
    )
    secret_key_secret: str = Field(
        default="lychd_app_secret_key",
        description=(
            "Name of the secret that holds the application key. Vessel reads it from a file of that name "
            "under /run/secrets and nowhere else, and enables CSRF protection when the file exists."
        ),
    )
    csrf_cookie_name: str = Field(default="csrftoken", description="Name of the cookie that carries the CSRF token.")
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

    @model_validator(mode="before")
    @classmethod
    def refuse_application_key(cls, data: object) -> object:
        """Refuse the application key in the settings, with the place to put it instead.

        Args:
            data (object): Raw settings before validation.

        Returns:
            object: The same data when it carries no key.

        Raises:
            ValueError: A key was supplied as a setting.
        """
        # Narrowing a copy keeps the type of data, which is returned unchanged.
        candidate: object = data
        given = cast("dict[str, object]", candidate) if isinstance(candidate, dict) else {}
        if "secret_key" in given:
            message = (
                "server.web.secret_key is not accepted, because the application key never comes from settings "
                "or the environment. Put the key in a secret file and name the file in server.web.secret_key_secret."
            )
            raise ValueError(message)
        return data


class LoggingSettings(BaseModel):
    """Log levels, output format, and fields extracted from requests and responses."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = Field(
        default="INFO", description="Minimum level for application log records."
    )
    json_format: bool | None = Field(
        default=None,
        description="True emits JSON and false emits console text. Omission selects console text if either output stream is a terminal.",
    )
    request_fields: list[RequestExtractorField] = Field(
        default_factory=lambda: ["path", "method", "query", "path_params"],
        description="Request attributes included in each request log record.",
    )
    response_fields: list[ResponseExtractorField] = Field(
        default_factory=lambda: ["status_code"], description="Response attributes included in each request log record."
    )
    sqlalchemy_level: int = Field(
        default=30,
        description="Numeric Python log level for SQLAlchemy. The engine logger uses INFO or a less verbose level.",
    )
    queues_level: int = Field(default=30, description="Numeric Python log level for the job queue.")
    granian_level: int = Field(default=30, description="Numeric Python log level for the Granian HTTP server.")
    pydantic_ai_level: int = Field(default=10, description="Numeric Python log level for Pydantic AI.")


class ServerSettings(BaseModel):
    """Server listener, worker process options, and application component settings."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    host: str = Field(
        default=DEFAULT_SERVER_HOST,
        min_length=1,
        description="Address Vessel listens on. In a container, bind listens on all of the container's interfaces instead.",
    )
    port: Annotated[int, HOST_PORT] = Field(
        default=DEFAULT_SERVER_PORT, ge=1, le=65535, description="TCP port for Vessel's HTTP API on host loopback."
    )
    reload: bool = Field(default=False, description="Restart the server when source files change. For development.")
    workers: int = Field(default=1, ge=1, description="Number of HTTP worker processes.")
    keep_alive: int = Field(default=65, ge=0, description="Seconds to keep an idle HTTP connection open.")
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    web: WebSettings = Field(default_factory=WebSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    jobs: ServerJobsSettings = Field(default_factory=ServerJobsSettings)
