"""The llama.cpp runtime: official release binaries, downloaded into LYCHD_HOME/runtime.

LychD never uses a system-wide llama.cpp (Homebrew, apt, ...). Set LYCHD_LLAMA_SERVER to
point at your own `llama-server` binary while developing.
"""

from __future__ import annotations

import os
import platform
import shutil
import sys
import tarfile
import zipfile
from dataclasses import dataclass
from pathlib import Path

from lychd.config.settings import Paths
from lychd.system.services.download import download

LLAMA_BUILD = "b12722"
_RELEASE_URL = "https://github.com/ggml-org/llama.cpp/releases/download/{build}/{file}"

# (os, cpu, variant) -> (archive name suffix, sha256). Checksums are GitHub's asset digests.
_ASSETS: dict[tuple[str, str, str], tuple[str, str]] = {
    ("macos", "arm64", "metal"): ("macos-arm64.tar.gz", "e940a93856765eff3b2d9c663d123bbeafa06f3220ceaafb0f2382f33983ea3f"),
    ("macos", "x64", "metal"): ("macos-x64.tar.gz", "119f9880beb7b4a6a2dcf1f28668bb6a4b714d235c305cf0230cf9359ef6e9ce"),
    ("linux", "x64", "vulkan"): ("ubuntu-vulkan-x64.tar.gz", "c41f31f5d7375b9427f28d2ef3ade24161dcd01488e191e7dc6430fc7b110ee6"),
    ("linux", "x64", "cpu"): ("ubuntu-x64.tar.gz", "52644621cbcbd34d276786c1250a1c7c7506d300e513cc28e840b405847f0351"),
    ("linux", "arm64", "vulkan"): ("ubuntu-vulkan-arm64.tar.gz", "75ce50d37e581345fda270ad1d394f4ca2525ddc3e2fbf2b0332748b2874b26e"),
    ("linux", "arm64", "cpu"): ("ubuntu-arm64.tar.gz", "5c9961b64c13b48a26135707f95e1e247622aecf4c589eb01b7b94c8499e103b"),
    ("windows", "x64", "vulkan"): ("win-vulkan-x64.zip", "1241fdbe50964b74bad10b873688fb95aad3504fd7b159f80a59f59fbddb31f8"),
    ("windows", "x64", "cpu"): ("win-cpu-x64.zip", "8e0bccb6f41a84ed623084af28530912c96c4194e1fbdce829af3bb2348e1edf"),
    ("windows", "arm64", "cpu"): ("win-cpu-arm64.zip", "4c4ada3d09b2b08e77de486d724de0c5817bd8c6f1eaf67c3332daaddae31984"),
}

_DEFAULT_VARIANT = {"macos": "metal", "linux": "vulkan", "windows": "vulkan"}


class LlamaRuntimeError(RuntimeError):
    pass


@dataclass(frozen=True)
class Asset:
    os: str
    cpu: str
    variant: str
    file: str
    sha256: str

    @property
    def url(self) -> str:
        return _RELEASE_URL.format(build=LLAMA_BUILD, file=self.file)

    @property
    def install_dir_name(self) -> str:
        return f"{LLAMA_BUILD}-{self.variant}"


def current_platform() -> tuple[str, str]:
    os_name = {"darwin": "macos", "win32": "windows"}.get(sys.platform, sys.platform)
    if os_name.startswith("linux"):
        os_name = "linux"
    machine = platform.machine().lower()
    cpu = {"arm64": "arm64", "aarch64": "arm64", "x86_64": "x64", "amd64": "x64"}.get(machine, machine)
    return os_name, cpu


def select_asset(os_name: str, cpu: str, variant: str | None = None) -> Asset:
    """Pick the release archive for this OS/CPU. LYCHD_LLAMA_VARIANT=cpu|vulkan overrides."""
    variant = variant or _DEFAULT_VARIANT.get(os_name, "cpu")
    key = (os_name, cpu, variant)
    if key not in _ASSETS and variant != "cpu" and os_name != "macos":
        key = (os_name, cpu, "cpu")  # no GPU build for this CPU: fall back to CPU
    if key not in _ASSETS:
        supported = sorted({f"{o}/{c}" for o, c, _ in _ASSETS})
        raise LlamaRuntimeError(f"No llama.cpp build for {os_name}/{cpu}/{variant}. Supported: {', '.join(supported)}")
    suffix, sha = _ASSETS[key]
    return Asset(key[0], key[1], key[2], f"llama-{LLAMA_BUILD}-bin-{suffix}", sha)


def _asset() -> Asset:
    return select_asset(*current_platform(), os.environ.get("LYCHD_LLAMA_VARIANT") or None)


def _exe_name() -> str:
    return "llama-server.exe" if sys.platform == "win32" else "llama-server"


def find_llama_server(p: Paths) -> Path | None:
    """Return the llama-server to use, or None if `lychd setup` hasn't installed one."""
    override = os.environ.get("LYCHD_LLAMA_SERVER")
    if override:
        return Path(override)
    install = p.runtime / "llama.cpp" / _asset().install_dir_name
    if not install.is_dir():
        return None
    return next(install.rglob(_exe_name()), None)


def install(p: Paths) -> Path:
    """Download and unpack the pinned llama.cpp build for this machine (idempotent)."""
    existing = find_llama_server(p)
    if existing:
        print(f"  llama.cpp {LLAMA_BUILD}: already installed")
        return existing

    asset = _asset()
    downloads = p.runtime / "downloads"
    archive = downloads / asset.file
    download(asset.url, archive, asset.sha256, f"llama.cpp {LLAMA_BUILD} ({asset.os} {asset.cpu} {asset.variant})")

    target = p.runtime / "llama.cpp" / asset.install_dir_name
    tmp = target.with_name(target.name + ".tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    if asset.file.endswith(".zip"):
        with zipfile.ZipFile(archive) as z:
            z.extractall(tmp)
    else:
        with tarfile.open(archive) as t:
            t.extractall(tmp, filter="data")  # refuses absolute paths and links leaving tmp
    shutil.rmtree(target, ignore_errors=True)
    tmp.replace(target)
    archive.unlink()  # keep only the unpacked runtime

    exe = next(target.rglob(_exe_name()), None)
    if exe is None:
        raise LlamaRuntimeError(f"{asset.file} did not contain {_exe_name()}")
    print(f"  llama.cpp {LLAMA_BUILD}: installed")
    return exe
