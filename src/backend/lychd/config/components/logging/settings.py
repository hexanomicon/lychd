"""Define LoggingSettings for the [server.logging] configuration table."""

from typing import Literal

from pydantic import BaseModel, Field

# Codex tooling validates these fields without importing Litestar.
type RequestLogField = Literal[
    "path", "method", "content_type", "headers", "cookies", "query", "path_params", "body", "scheme", "client"
]
type ResponseLogField = Literal["status_code", "headers", "body", "cookies"]


class LoggingSettings(BaseModel):
    """Log levels, output format, and fields extracted from requests and responses."""

    level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    json_format: bool | None = Field(
        default=None,
        description="True emits JSON and false emits console text. Omission selects console text if either output stream is a terminal.",
    )
    request_fields: list[RequestLogField] = Field(
        default_factory=lambda: ["path", "method", "query", "path_params"],
    )
    response_fields: list[ResponseLogField] = Field(default_factory=lambda: ["status_code"])
    sqlalchemy_level: int = Field(
        default=30,
        description="Numeric Python log level for SQLAlchemy. The engine logger uses INFO or a less verbose level.",
    )
    queues_level: int = 30
    granian_level: int = 30
    pydantic_ai_level: int = 10
