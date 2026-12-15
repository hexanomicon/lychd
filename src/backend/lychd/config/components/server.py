"""Define listener settings and compose the server configuration."""

from typing import Annotated

from pydantic import BaseModel, Field

from lychd.config.components.constants import DEFAULT_SERVER_HOST, DEFAULT_SERVER_PORT
from lychd.config.components.db import DatabaseSettings
from lychd.config.components.jobs import ServerJobsSettings
from lychd.config.components.logging.settings import LoggingSettings
from lychd.config.components.web import WebSettings
from lychd.config.utils.unique import HOST_PORT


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
