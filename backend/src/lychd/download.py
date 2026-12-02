"""Resumable, checksum-verified downloads. Used by `lychd setup` only."""

from __future__ import annotations

import hashlib
import sys
import time
from pathlib import Path

import httpx

CHUNK = 1 << 20  # 1 MiB


class DownloadError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def _fmt(n: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1000 or unit == "GB":
            return f"{n:.0f} {unit}" if unit in ("B", "KB") else f"{n:.1f} {unit}"
        n /= 1000
    return f"{n:.1f} GB"


def download(url: str, dest: Path, sha256: str, label: str) -> None:
    """Download `url` to `dest`, resuming a previous partial download, and verify sha256.

    The file only appears at `dest` once its checksum matches, so a present `dest` is
    always complete.
    """
    if dest.exists():
        print(f"  {label}: already downloaded")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")

    h = hashlib.sha256()
    have = 0
    if part.exists():
        with part.open("rb") as f:
            for block in iter(lambda: f.read(CHUNK), b""):
                h.update(block)
        have = part.stat().st_size

    headers = {"Range": f"bytes={have}-"} if have else {}
    timeout = httpx.Timeout(30.0, read=120.0)
    with httpx.stream("GET", url, headers=headers, follow_redirects=True, timeout=timeout) as r:
        if r.status_code == 416:
            pass  # the partial file is already complete; verify it below
        elif r.status_code == 200 or r.status_code == 206:
            if have and r.status_code == 200:  # server ignored the Range header: start over
                h, have = hashlib.sha256(), 0
            total = have + int(r.headers.get("content-length", 0))
            mode = "ab" if have else "wb"
            done, last = have, 0.0
            with part.open(mode) as f:
                for block in r.iter_bytes(CHUNK):
                    f.write(block)
                    h.update(block)
                    done += len(block)
                    now = time.monotonic()
                    if sys.stderr.isatty() and now - last > 0.5:
                        last = now
                        pct = f"{done / total:5.1%}" if total else ""
                        print(f"\r  {label}: {_fmt(done)} / {_fmt(total)} {pct}", end="", file=sys.stderr)
            if sys.stderr.isatty():
                print(file=sys.stderr)
        else:
            raise DownloadError(f"{label}: download failed with HTTP {r.status_code} from {url}")

    actual = h.hexdigest() if r.status_code != 416 else sha256_file(part)
    if actual != sha256:
        part.unlink(missing_ok=True)
        raise DownloadError(
            f"{label}: checksum mismatch (expected {sha256[:12]}…, got {actual[:12]}…). "
            "The partial file was deleted; run `lychd setup` again."
        )
    part.replace(dest)
    print(f"  {label}: downloaded and verified")
