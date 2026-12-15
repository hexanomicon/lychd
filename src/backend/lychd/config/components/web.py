"""Validate web application metadata, CORS, and CSRF settings."""

from pathlib import Path
from typing import Self

from pydantic import BaseModel, Field, SecretStr

from lychd.config.components.constants import APP_NAME, DEFAULT_VESSEL_IMAGE
from lychd.config.utils.credentials import read_credential_file


class WebSettings(BaseModel):
    """Web application metadata, CORS origins, and CSRF options."""

    name: str = Field(default=APP_NAME, min_length=1, description="Application name shown as the OpenAPI title.")
    debug: bool = False
    image: str = Field(default=DEFAULT_VESSEL_IMAGE, description="Container image reference for Vessel.")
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
    secret_key_file: Path | None = Field(default=None, description="Absolute path to the CSRF signing key file.")
    csrf_cookie_name: str = "csrftoken"
    csrf_cookie_secure: bool = Field(default=False, description="Require HTTPS when browsers send the CSRF cookie.")
    nexus_read_token: SecretStr | None = Field(
        default=None,
        min_length=1,
        exclude=True,
        repr=False,
        description="Operator bearer token for reading files under the configured workspace roots. Omission disables access.",
    )
    nexus_read_token_file: Path | None = Field(default=None, description="Absolute path to the Nexus read token file.")
    nexus_operator_token: SecretStr | None = Field(
        default=None,
        min_length=1,
        exclude=True,
        repr=False,
        description="Operator bearer token for Nexus sandbox settings and directory selection. Omission disables access.",
    )
    nexus_operator_token_file: Path | None = Field(
        default=None, description="Absolute path to the Nexus operator token file."
    )

    def resolve_credentials(self) -> Self:
        """Read the credentials explicitly configured as files for this server.

        Returns:
            Self: Web settings populated with the credentials used by HTTP middleware and guards.

        Raises:
            OSError: A configured credential file is missing or unreadable.
            ValueError: A credential has two sources, or its file contains invalid or empty text.
        """
        credentials = (
            ("secret_key", self.secret_key, self.secret_key_file),
            ("nexus_read_token", self.nexus_read_token, self.nexus_read_token_file),
            ("nexus_operator_token", self.nexus_operator_token, self.nexus_operator_token_file),
        )
        loaded: dict[str, SecretStr] = {}
        for field, value, path in credentials:
            if path is None:
                continue
            if value is not None:
                message = f"Configure either server.web.{field} or server.web.{field}_file."
                raise ValueError(message)
            loaded[field] = SecretStr(read_credential_file(path))
        return self.model_copy(update=loaded)
