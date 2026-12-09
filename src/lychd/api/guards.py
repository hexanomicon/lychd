"""Route guards shared by the Altar API: `local_host_only`.

LychD listens on 127.0.0.1, but a web page in the operator's browser can still reach it. A page on
another site cannot send JSON here without a CORS preflight, which LychD does not approve. Through
DNS rebinding, however, an attacker's domain can resolve to 127.0.0.1 and look same-origin. The
browser still sends the attacker's name in the Host header, so accepting only local host names
closes that path for routes that change grants or run commands.
"""

from typing import Any, Final

from litestar.connection import ASGIConnection
from litestar.exceptions import PermissionDeniedException
from litestar.handlers.base import BaseRouteHandler

LOCAL_HOSTS: Final = frozenset({"127.0.0.1", "localhost", "::1"})


def local_host_only(connection: ASGIConnection[Any, Any, Any, Any], _: BaseRouteHandler) -> None:
    """Refuse requests whose Host header does not name this machine.

    Args:
        connection: The incoming request.
        _: The route handler being guarded.

    Raises:
        PermissionDeniedException: The Host header is not 127.0.0.1, localhost or ::1.
    """
    if connection.url.hostname not in LOCAL_HOSTS:
        raise PermissionDeniedException(detail="LychD answers only requests addressed to 127.0.0.1 or localhost")
