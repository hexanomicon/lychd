"""Report how Nexus may change the Codex."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Literal

from litestar import get
from msgspec import Struct

from lychd.config.settings import CodexMode, codex_mode
from lychd.domain.altar.nexus.security import NEXUS_OPERATOR_SCHEME, require_bearer

if TYPE_CHECKING:
    from litestar.handlers import HTTPRouteHandler
    from pydantic import SecretStr


class CodexStatus(Struct, frozen=True, rename="camel"):
    """The Codex mode and how a saved change takes effect."""

    mode: CodexMode
    restart_only: bool
    reactor: Literal["connected", "unreachable", "not-used"]
    captured_at: datetime


def build_codex_route(token: SecretStr | None) -> HTTPRouteHandler:
    """Register the Codex status that every Nexus view shares.

    Args:
        token (SecretStr | None): Operator credential, or None to disable the operation.

    Returns:
        HTTPRouteHandler: The read-only status route.
    """

    @get(
        "/nexus/codex",
        operation_id="getNexusCodex",
        guards=[require_bearer(token)],
        security=[{NEXUS_OPERATOR_SCHEME: []}],
        response_headers={"Cache-Control": "no-store"},
        opt={"exclude_http_body_logging": True},
        sync_to_thread=True,
    )
    def status() -> CodexStatus:
        """Show whether Nexus may save to the Codex.

        Returns:
            CodexStatus: The effective mode, checked for this request.
        """
        # Vessel reads lychd.toml only when it starts, and no Reactor reports changes to it.
        return CodexStatus(codex_mode(), restart_only=True, reactor="not-used", captured_at=datetime.now(UTC))

    return status
