"""The default local models (GGUF), pinned by repository commit and sha256."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from lychd.config.settings import Paths
from lychd.system.services.download import download


@dataclass(frozen=True)
class ModelSpec:
    role: str  # "chat" or "embed"
    repo: str
    commit: str
    file: str
    size: int
    sha256: str
    license: str

    @property
    def url(self) -> str:
        return f"https://huggingface.co/{self.repo}/resolve/{self.commit}/{self.file}"

    def path(self, p: Paths) -> Path:
        return p.models / self.file


CHAT = ModelSpec(
    role="chat",
    repo="lmstudio-community/Qwen3-4B-Instruct-2507-GGUF",
    commit="4edb920b6f14e3b9284d4502a6485103d72cde05",
    file="Qwen3-4B-Instruct-2507-Q4_K_M.gguf",
    size=2_497_280_448,
    sha256="8cdb57cbb880d313736a9bc4e3d3d2485f145b5e19cf33783746e753e82641fc",
    license="Apache-2.0",
)

EMBED = ModelSpec(
    role="embed",
    repo="Qwen/Qwen3-Embedding-0.6B-GGUF",
    commit="370f27d7550e0def9b39c1f16d3fbaa13aa67728",
    file="Qwen3-Embedding-0.6B-Q8_0.gguf",
    size=639_150_592,
    sha256="06507c7b42688469c4e7298b0a1e16deff06caf291cf0a5b278c308249c3e439",
    license="Apache-2.0",
)

# Embedding settings that must match EMBED. Changing the model changes EMBED_MODEL_ID,
# which makes `lychd ingest` re-embed every document.
EMBED_DIM = 1024
EMBED_MODEL_ID = f"{EMBED.file}@{EMBED.commit[:12]}"
# Qwen3-Embedding wants an instruction on queries only; documents are embedded as-is.
EMBED_QUERY_PREFIX = "Instruct: Given a question, retrieve passages from the user's documents that answer it\nQuery:"


def pull(spec: ModelSpec, p: Paths) -> Path:
    dest = spec.path(p)
    download(spec.url, dest, spec.sha256, f"{spec.role} model {spec.file} ({spec.size / 1e9:.1f} GB)")
    return dest


def missing(p: Paths) -> list[ModelSpec]:
    return [m for m in (CHAT, EMBED) if not m.path(p).exists()]
