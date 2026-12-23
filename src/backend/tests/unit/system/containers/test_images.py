"""Verify that bind pins local images to the build on this machine."""

import subprocess

import pytest

from lychd.system.containers import images
from lychd.system.containers.definitions import ContainerService, Deployment
from lychd.system.containers.images import pin_local_images


def _deployment(*services: ContainerService) -> Deployment:
    """Wrap services in a deployment.

    Args:
        *services (ContainerService): Services to include.

    Returns:
        Deployment: The services on one network, with one existing note.
    """
    return Deployment("net", (), services, ("earlier note",))


@pytest.mark.unit
@pytest.mark.parametrize(
    ("image", "pinned"),
    [
        ("localhost/lychd:latest", "localhost/lychd@sha256:1"),
        ("localhost:5000/lychd", "localhost:5000/lychd@sha256:1"),
        ("localhost/lychd@sha256:0", "localhost/lychd@sha256:0"),
    ],
)
def test_local_images_are_pinned(monkeypatch: pytest.MonkeyPatch, image: str, pinned: str) -> None:
    """Replace a tag, keep a digest the operator chose, and leave downloaded images alone.

    Args:
        monkeypatch (pytest.MonkeyPatch): Replaces the lookup in Podman.
        image (str): Configured reference.
        pinned (str): Expected reference.
    """
    monkeypatch.setattr(
        images, "local_digest", {"localhost/lychd:latest": "sha256:1", "localhost:5000/lychd": "sha256:1"}.get
    )
    local = ContainerService(id="v", description="v", image=image, local_image=True)
    remote = ContainerService(id="p", description="p", image="localhost/lychd:latest")

    deployment = pin_local_images(_deployment(local, remote))

    assert [service.image for service in deployment.services] == [pinned, "localhost/lychd:latest"]
    assert deployment.notes == ("earlier note",)


@pytest.mark.unit
@pytest.mark.parametrize("error", [FileNotFoundError("podman"), subprocess.CalledProcessError(125, "podman")])
def test_missing_image_is_noted_once(monkeypatch: pytest.MonkeyPatch, error: Exception) -> None:
    """Keep the tag and tell the operator, whether the image or Podman itself is missing.

    Args:
        monkeypatch (pytest.MonkeyPatch): Makes the lookup fail.
        error (Exception): Failure to raise.
    """

    def fail(*_args: object, **_options: object) -> None:
        """Fail like the command.

        Raises:
            Exception: The chosen failure.
        """
        raise error

    monkeypatch.setattr(subprocess, "run", fail)
    services = [ContainerService(id=name, description=name, image="localhost/x:1", local_image=True) for name in "ab"]

    deployment = pin_local_images(_deployment(*services))

    assert [service.image for service in deployment.services] == ["localhost/x:1"] * 2
    assert deployment.notes[1:] == ("image localhost/x:1 is not on this machine yet. Build it, then run bind again.",)
