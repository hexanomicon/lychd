# The Vessel image. It is built on the machine that runs it, and the same image runs the long-lived
# supervisor and the short-lived `lychd db prepare` job through different commands.
#
# Build: podman build --tag localhost/lychd:latest --file Containerfile .
#
# The image holds no secret and no lychd.toml. Credentials arrive as files under /run/secrets, and the
# deployment definition supplies the listener address, so this file does not set one.

# Pinned by digest, so a moved tag cannot change what gets built. Update the digest on purpose.
ARG PYTHON_IMAGE=docker.io/library/python:3.14-slim@sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0

# --- Builder: installs the locked dependencies and the package. Nothing from here ships except /opt/venv. ---
FROM ${PYTHON_IMAGE} AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN pip install --no-cache-dir "uv==0.8.17"

WORKDIR /build

# Dependencies first, so that a source change does not reinstall them.
COPY pyproject.toml uv.lock README.md LICENSE ./
RUN uv sync --locked --extra server --no-dev --no-install-project

COPY src/backend src/backend
RUN uv sync --locked --extra server --no-dev --no-editable

COPY container/third_party_notices.py /tmp/third_party_notices.py
RUN mkdir -p /licenses \
    && /opt/venv/bin/python /tmp/third_party_notices.py /licenses/THIRD_PARTY_NOTICES

# --- Final: the same base, the finished environment and nothing else. No build tools, no uv, no sources. ---
FROM ${PYTHON_IMAGE}

ENV PATH="/opt/venv/bin:${PATH}" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

COPY --from=builder /opt/venv /opt/venv
COPY --from=builder /licenses /licenses
COPY LICENSE /licenses/LICENSE

# A numeric user, so that a plain `podman run` works. The deployment definition maps the host user over it.
# The image relies on no home directory and no writable application directory. The only place it writes
# is the temporary directory, where the supervisor keeps the Ghoul's state file.
USER 10001:10001

EXPOSE 7134

# Runs HTTP, then the Ghoul. Override the command to run the preparation job: `lychd db prepare`.
CMD ["python", "-m", "lychd.runtime"]
