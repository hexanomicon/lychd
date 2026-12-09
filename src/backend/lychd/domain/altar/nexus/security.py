"""Build guards for the separately configured Nexus bearer credentials."""

from __future__ import annotations

from hmac import compare_digest
from typing import TYPE_CHECKING, Final

from litestar.exceptions import NotAuthorizedException
from litestar.openapi.spec import SecurityScheme

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from litestar.connection import ASGIConnection
    from litestar.datastructures import State
    from litestar.handlers import BaseRouteHandler
    from pydantic import SecretStr

NEXUS_SECURITY_SCHEME: Final = "NexusBearer"
NEXUS_OPERATOR_SCHEME: Final = "NexusOperator"
NEXUS_SCHEMES: Final = {
    NEXUS_SECURITY_SCHEME: SecurityScheme(type="http", scheme="bearer", description="Operator file preview token"),
    NEXUS_OPERATOR_SCHEME: SecurityScheme(type="http", scheme="bearer", description="Nexus sandbox settings token"),
}


type NexusGuard = Callable[[ASGIConnection[object, object, object, State], BaseRouteHandler], Awaitable[None]]


def require_bearer(expected: SecretStr | None) -> NexusGuard:
    """Require the credential assigned to this operation.

    Args:
        expected (SecretStr | None): Expected value, or None to disable the operation.

    Returns:
        NexusGuard: Litestar request guard, returning 401 on absent or invalid credentials.
    """

    async def guard(connection: ASGIConnection[object, object, object, State], _handler: BaseRouteHandler) -> None:
        """Check the Authorization header before processing a request.

        Args:
            connection (ASGIConnection[object, object, object, State]): Inbound HTTP connection.
            _handler (BaseRouteHandler): Route selected by Litestar.

        Raises:
            NotAuthorizedException: The operation is disabled or the token is invalid.
        """
        scheme, _, value = connection.headers.get("Authorization", "").partition(" ")
        if (
            expected is None
            or scheme.lower() != "bearer"
            or not compare_digest(value.encode(), expected.get_secret_value().encode())
        ):
            raise NotAuthorizedException(headers={"WWW-Authenticate": "Bearer"})

    return guard
