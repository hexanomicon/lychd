"""Check what the Codex asks for against what the operator approved on the host.

check_policy is the entry point. Vessel may be allowed to write the Codex, so the approvals live in
policy.toml under the Crypt's private reactor/ folder, which no container can change. The defaults in
lychd.toml need no approval.
"""

from pathlib import Path
from typing import Annotated, Final, NamedTuple

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from lychd.config.codex import Codex, read_document
from lychd.config.runes.animation import SoulstoneConfig
from lychd.config.server import ServerSettings
from lychd.config.settings import LychdSettings
from lychd.system.containers.deployment import soulstone_mounts
from lychd.system.linux.constants import QUADLET_SEARCH_DIR
from lychd.system.paths import SystemPaths

# SELinux labels change neither the content nor the owner of a folder. Other options, such as U, do.
_LABELS: Final = {"z", "Z"}


def _expand_home(path: Path) -> Path:
    """Expand a leading ~ in an approved folder.

    Args:
        path (Path): Folder as written in policy.toml.

    Returns:
        Path: The folder with the home directory filled in.

    Raises:
        ValueError: The home directory is unknown, usually because no such user exists.
    """
    try:
        return path.expanduser()
    except RuntimeError as error:
        message = f"{str(path)!r} names a home directory that cannot be found"
        raise ValueError(message) from error


type HostFolder = Annotated[Path, AfterValidator(_expand_home)]
"""Approved host folder, which the operator may write with ~."""


class Policy(BaseModel):
    """What containers may use beyond the defaults, as approved in policy.toml."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    images: list[str] = Field(
        default_factory=list,
        description="Container images. A name without a tag or digest approves every version of that image.",
    )
    read_only: list[HostFolder] = Field(
        default_factory=list, description="Host folders that containers may read. Does not cover folders inside them."
    )
    read_write: list[HostFolder] = Field(
        default_factory=list, description="Host folders that containers may change. Does not cover folders inside them."
    )
    secrets: list[str] = Field(default_factory=list, description="Names of Podman secrets that containers may read.")
    devices: list[str] = Field(default_factory=list, description="Host devices, written as in the Rune.")
    ports: list[int] = Field(default_factory=list, description="Host loopback ports that containers may listen on.")


class _Folder(NamedTuple):
    """A host folder that the Codex chooses for a container.

    Attributes:
        setting (str): Setting that asks for it.
        source (str): Folder as written in the Codex.
        read_only (bool): The container leaves the folder and its owner unchanged.
    """

    setting: str
    source: str
    read_only: bool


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
    problems: list[str] = []
    policy = read_document(file, Policy, str(file), problems)
    if policy is None:
        return problems
    folders = _folders(codex)
    return [
        *(
            f"{setting}: {value!r} is not approved. To allow it, add it to {table} in {file}."
            for setting, value, table in [*_unapproved_values(codex, policy), *_unapproved_folders(folders, policy)]
        ),
        *_exposed(folders, paths),
    ]


def _unapproved_values(codex: Codex, policy: Policy) -> list[tuple[str, str | int, str]]:
    """List the images, secrets, ports and devices that need approval.

    Each setting in lychd.toml may keep its own default. Runes have no approved defaults.

    Args:
        codex (Codex): Settings and runes to check.
        policy (Policy): The operator's approvals.

    Returns:
        list[tuple[str, str | int, str]]: Setting, value and policy table of each unapproved value.
    """
    server, default = codex.settings.server, ServerSettings()
    soulstones = [(source, rune) for source, rune in codex.runes.items() if isinstance(rune, SoulstoneConfig)]
    images = [
        ("lychd.toml: server.web.image", server.web.image, default.web.image),
        ("lychd.toml: server.database.image", server.database.image, default.database.image),
        *((f"{source}: image", rune.image, None) for source, rune in soulstones),
    ]
    secrets = [
        ("lychd.toml: server.web.secret_key_secret", server.web.secret_key_secret, default.web.secret_key_secret),
        (
            "lychd.toml: server.database.password_secret",
            server.database.password_secret,
            default.database.password_secret,
        ),
    ]
    ports = [
        ("lychd.toml: server.port", server.port, default.port),
        ("lychd.toml: server.database.port", server.database.port, default.database.port),
        *((f"{source}: port", rune.port, None) for source, rune in soulstones if rune.port is not None),
    ]
    devices = [(f"{source}: devices", device) for source, rune in soulstones for device in rune.devices]
    return [
        *((at, image, "images") for at, image, known in images if image != known and not _allows_image(policy, image)),
        *((at, secret, "secrets") for at, secret, known in secrets if secret not in {known, *policy.secrets}),
        *((at, port, "ports") for at, port, known in ports if port not in {known, *policy.ports}),
        *((at, device, "devices") for at, device in devices if device not in policy.devices),
    ]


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


def _folders(codex: Codex) -> list[_Folder]:
    """List every host folder that the Codex chooses for a container.

    Args:
        codex (Codex): Settings and runes that name folders.

    Returns:
        list[_Folder]: Each folder once per setting and kind of access.
    """
    lychd = codex.settings.lychd
    folders = [
        _Folder("lychd.toml: lychd.library_sources", str(path), read_only=True) for path in lychd.library_sources
    ]
    folders += [_Folder("lychd.toml: lychd.work_sources", str(path), read_only=False) for path in lychd.work_sources]
    for source, rune in codex.runes.items():
        if isinstance(rune, SoulstoneConfig):
            setting = "lychd.toml: lychd.models_dir" if rune.mounts is None else f"{source}: mounts"
            folders += [
                _Folder(setting, mount.source, read_only=set(mount.options) - _LABELS == {"ro"})
                for mount in soulstone_mounts(rune, lychd.models_dir)
            ]
    # Several Soulstones can share models_dir.
    return list(dict.fromkeys(folders))


def _unapproved_folders(folders: list[_Folder], policy: Policy) -> list[tuple[str, str, str]]:
    """List the folders that need approval.

    Only the exact folder counts. A container that may change an approved folder could otherwise put a
    link inside it and ask for the link's target.

    Args:
        folders (list[_Folder]): Folders that the Codex asks for.
        policy (Policy): The operator's approvals.

    Returns:
        list[tuple[str, str, str]]: Setting, folder and policy table of each unapproved folder.
    """
    writable = set(policy.read_write)
    readable = {LychdSettings().models_dir.expanduser(), *policy.read_only, *writable}
    return [
        (folder.setting, folder.source, "read_only" if folder.read_only else "read_write")
        for folder in folders
        if Path(folder.source).expanduser() not in (readable if folder.read_only else writable)
    ]


def _exposed(folders: list[_Folder], paths: SystemPaths) -> list[str]:
    """Find mounts that would let a container approve its own requests, even if the operator allowed them.

    Args:
        folders (list[_Folder]): Folders that the Codex asks for.
        paths (SystemPaths): Host directories that hold the policy and the service files.

    Returns:
        list[str]: One message per mount and protected folder.
    """
    config_home = paths.config.parent
    protected = [
        path.resolve() for path in (paths.policy_file.parent, config_home / QUADLET_SEARCH_DIR, config_home / "systemd")
    ]
    problems: list[str] = []
    for folder in folders:
        if folder.read_only:
            continue
        source = Path(folder.source).expanduser().resolve()
        problems.extend(
            f"{folder.setting}: {folder.source!r} would let a container change {path}, "
            "which controls what containers may do."
            for path in protected
            if path.is_relative_to(source) or source.is_relative_to(path)
        )
    return problems
