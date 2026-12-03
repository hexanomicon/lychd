"""Where LychD keeps its files and which ports it uses. Both can be changed with env vars.

Everything LychD downloads or creates on disk lives under one folder, LYCHD_HOME
(default ``~/.lychd``), so it can be measured and deleted in one go. The only things
outside it are the Postgres container, volume and image, which the container engine
stores and which are all named or labelled ``lychd``.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _env_int(name: str, default: int) -> int:
    value = os.environ.get(name)
    if not value:
        return default
    try:
        return int(value)
    except ValueError:
        raise SystemExit(f"{name} must be a number, got {value!r}") from None


@dataclass(frozen=True)
class Ports:
    api: int
    postgres: int
    chat: int
    embed: int


def ports() -> Ports:
    return Ports(
        api=_env_int("LYCHD_API_PORT", 7700),
        postgres=_env_int("LYCHD_PG_PORT", 7701),
        chat=_env_int("LYCHD_CHAT_PORT", 7702),
        embed=_env_int("LYCHD_EMBED_PORT", 7703),
    )


PORT_ENV_VARS = {
    "api": "LYCHD_API_PORT",
    "postgres": "LYCHD_PG_PORT",
    "chat": "LYCHD_CHAT_PORT",
    "embed": "LYCHD_EMBED_PORT",
}


@dataclass(frozen=True)
class Paths:
    home: Path

    @property
    def runtime(self) -> Path:
        return self.home / "runtime"

    @property
    def models(self) -> Path:
        return self.home / "models"

    @property
    def secrets(self) -> Path:
        return self.home / "secrets"

    @property
    def logs(self) -> Path:
        return self.home / "logs"

    @property
    def run(self) -> Path:
        return self.home / "run"

    @property
    def pids(self) -> Path:
        return self.run / "pids.json"

    @property
    def pg_password_file(self) -> Path:
        return self.secrets / "pg_password"

    def ensure(self) -> None:
        for d in (self.runtime, self.models, self.secrets, self.logs, self.run):
            d.mkdir(parents=True, exist_ok=True)


def paths() -> Paths:
    home = os.environ.get("LYCHD_HOME")
    return Paths(Path(home).expanduser() if home else Path.home() / ".lychd")
