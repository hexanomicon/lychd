"""Reaching the running LychD API from the command line."""

from __future__ import annotations

import sys

import httpx

from lychd.config import settings
from lychd.config.constants import HOST


def api_url(path: str) -> str:
    return f"http://{HOST}:{settings.ports().api}{path}"


def not_running() -> int:
    print("LychD isn't running. Start it in another terminal with: lychd start", file=sys.stderr)
    return 1


def post(path: str, payload: dict) -> dict | None:
    """POST JSON to the API and return its reply, or None if LychD isn't running."""
    try:
        r = httpx.post(api_url(path), json=payload, timeout=None)
    except httpx.ConnectError:
        return None
    if r.status_code >= 400:
        raise SystemExit(f"Error {r.status_code}: {r.text}")
    return r.json()
