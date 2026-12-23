"""Check what the Codex asks for against what the operator approved on the host.

check_policy is the entry point. Vessel may be allowed to write the Codex, so the approvals live in
policy.toml under the Crypt's private reactor/ folder, which no container can change. The defaults in
lychd.toml need no approval.
"""

from pathlib import Path
from typing import Final

from pydantic import BaseModel, ConfigDict, Field

from lychd.config.codex import Codex, is_absent, parse_toml, validate_document
from lychd.config.runes.animation import SoulstoneConfig
from lychd.config.settings import SettingsDocument
from lychd.system.containers.definitions import Mount
from lychd.system.containers.deployment import soulstone_mounts
from lychd.system.paths import SystemPaths

# SELinux labels change neither the content nor the owner of a folder. Other options, such as U, do.
_LABELS: Final = {"z", "Z"}


class Policy(BaseModel):
    """What containers may use beyond the defaults, as approved in policy.toml."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    images: list[str] = Field(
        default_factory=list,
        description="Container images. A name without a tag or digest approves every version of that image.",
    )
    read_only: list[Path] = Field(
        default_factory=list, description="Host folders that containers may read. Does not cover folders inside them."
    )
    read_write: list[Path] = Field(
        default_factory=list, description="Host folders that containers may change. Does not cover folders inside them."
    )
    secrets: list[str] = Field(default_factory=list, description="Names of Podman secrets that containers may read.")
    devices: list[str] = Field(default_factory=list, description="Host devices, written as in the Rune.")
    ports: list[int] = Field(default_factory=list, description="Host loopback ports that containers may listen on.")


def check_policy(codex: Codex, paths: SystemPaths) -> list[str]:
    """Find everything in the Codex that the operator has not approved.

    Args:
        codex (Codex): Settings and runes to check.
        paths (SystemPaths): Host directories, including the one with policy.toml.

    Returns:
        list[str]: One message per problem, naming the setting and the approval it needs. An unreadable
            policy is the only problem reported, because nothing can be checked against it.
    """
    file = paths.policy_file
    policy = Policy()
    if not is_absent(file):
        problems: list[str] = []
        data = parse_toml(file, str(file), problems)
        loaded = None if data is None else validate_document(data, Policy, str(file), problems)
        if loaded is None:
            return problems
        policy = loaded
    return [
        *(
            f"{setting}: {value!r} is not approved. To allow it, add it to {table} in {file}."
            for setting, value, table in [*_settings(codex, policy), *_runes(codex, policy)]
        ),
        *_exposed(codex, paths),
    ]


def _settings(codex: Codex, policy: Policy) -> list[tuple[str, str | int, str]]:
    """List the values in lychd.toml that need approval.

    Args:
        codex (Codex): Settings to check.
        policy (Policy): The operator's approvals.

    Returns:
        list[tuple[str, str | int, str]]: Setting, value and policy table of each unapproved value.
    """
    server, default = codex.settings.server, SettingsDocument().server
    missing: list[tuple[str, str | int, str]] = []
    for setting, image, known in (
        ("web.image", server.web.image, default.web.image),
        ("database.image", server.database.image, default.database.image),
    ):
        if image != known and not _allows_image(policy, image):
            missing.append((f"lychd.toml: server.{setting}", image, "images"))
    for setting, secret, known in (
        ("web.secret_key_secret", server.web.secret_key_secret, default.web.secret_key_secret),
        ("database.password_secret", server.database.password_secret, default.database.password_secret),
    ):
        if secret not in {known, *policy.secrets}:
            missing.append((f"lychd.toml: server.{setting}", secret, "secrets"))
    for setting, port, known in (
        ("port", server.port, default.port),
        ("database.port", server.database.port, default.database.port),
    ):
        if port not in {known, *policy.ports}:
            missing.append((f"lychd.toml: server.{setting}", port, "ports"))
    missing.extend(
        (setting, mount.source, table)
        for setting, mount in _folders(codex)
        if (table := _missing_folder(policy, mount)) is not None
    )
    return missing


def _runes(codex: Codex, policy: Policy) -> list[tuple[str, str | int, str]]:
    """List the images, devices and ports in Soulstone runes that need approval.

    Args:
        codex (Codex): Runes to check.
        policy (Policy): The operator's approvals.

    Returns:
        list[tuple[str, str | int, str]]: Setting, value and policy table of each unapproved value.
    """
    missing: list[tuple[str, str | int, str]] = []
    for source, rune in codex.runes.items():
        if not isinstance(rune, SoulstoneConfig):
            continue
        if not _allows_image(policy, rune.image):
            missing.append((f"{source}: image", rune.image, "images"))
        if rune.port is not None and rune.port not in policy.ports:
            missing.append((f"{source}: port", rune.port, "ports"))
        missing.extend((f"{source}: devices", item, "devices") for item in rune.devices if item not in policy.devices)
    return missing


def _folders(codex: Codex) -> list[tuple[str, Mount]]:
    """List every host folder that the Codex chooses for a container.

    Args:
        codex (Codex): Settings and runes that name folders.

    Returns:
        list[tuple[str, Mount]]: Each mount with the setting that asks for it.
    """
    lychd = codex.settings.lychd
    folders = [("lychd.toml: lychd.library_sources", Mount(str(path), "", ("ro",))) for path in lychd.library_sources]
    folders += [("lychd.toml: lychd.work_sources", Mount(str(path), "")) for path in lychd.work_sources]
    for source, rune in codex.runes.items():
        if isinstance(rune, SoulstoneConfig):
            setting = "lychd.toml: lychd.models_dir" if rune.mounts is None else f"{source}: mounts"
            folders += [(setting, mount) for mount in soulstone_mounts(rune, lychd.models_dir)]
    # Several Soulstones can share models_dir.
    return list(dict.fromkeys(folders))


def _missing_folder(policy: Policy, mount: Mount) -> str | None:
    """Decide which approval a mount lacks.

    Only the exact folder counts. A container that may change an approved folder could otherwise put a
    link inside it and ask for the link's target.

    Args:
        policy (Policy): The operator's approvals.
        mount (Mount): Requested host folder and options.

    Returns:
        str | None: Policy table that would allow the mount, or None if it is already allowed.
    """
    source = Path(mount.source).expanduser()
    if source in {path.expanduser() for path in policy.read_write}:
        return None
    if not _is_read_only(mount):
        return "read_write"
    readable = {SettingsDocument().lychd.models_dir, *policy.read_only}
    return None if source in {path.expanduser() for path in readable} else "read_only"


def _is_read_only(mount: Mount) -> bool:
    """Decide whether a mount leaves the host folder unchanged.

    Args:
        mount (Mount): Requested host folder and options.

    Returns:
        bool: True if the only options are ro and SELinux labels.
    """
    return set(mount.options) - _LABELS == {"ro"}


def _allows_image(policy: Policy, image: str) -> bool:
    """Decide whether an image is approved.

    Args:
        policy (Policy): The operator's approvals.
        image (str): Image reference from the Codex.

    Returns:
        bool: True if the exact reference or the name without its version is approved.
    """
    path, slash, name = image.partition("@")[0].rpartition("/")
    return not {image, f"{path}{slash}{name.partition(':')[0]}"}.isdisjoint(policy.images)


def _exposed(codex: Codex, paths: SystemPaths) -> list[str]:
    """Find mounts that would let a container approve its own requests, even if the operator allowed them.

    Args:
        codex (Codex): Settings and runes that name folders.
        paths (SystemPaths): Host directories that hold the policy and the service files.

    Returns:
        list[str]: One message per mount.
    """
    services = paths.config.parent
    protected = [
        path.resolve() for path in (paths.policy_file.parent, services / "containers" / "systemd", services / "systemd")
    ]
    problems: list[str] = []
    for setting, mount in _folders(codex):
        source = Path(mount.source).expanduser().resolve()
        problems.extend(
            f"{setting}: {mount.source!r} would let a container change {path}, which controls what containers may do."
            for path in protected
            if not _is_read_only(mount) and (path.is_relative_to(source) or source.is_relative_to(path))
        )
    return problems
