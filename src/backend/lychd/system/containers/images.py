"""Pin images built on this machine to the exact build that exists when bind runs.

pin_local_images is the entry point. A rebuild under the same tag then takes effect only after another bind.
"""

import subprocess
from dataclasses import replace

from lychd.system.containers.definitions import Deployment


def local_digest(image: str) -> str | None:
    """Ask Podman for the digest of an image on this machine. Never downloads.

    Args:
        image (str): Image reference with a tag or without one.

    Returns:
        str | None: Digest such as sha256:0123, or None if Podman or the image is missing.
    """
    try:
        result = subprocess.run(  # noqa: S603 - fixed program, and -- ends the options
            ["podman", "image", "inspect", "--format", "{{.Digest}}", "--", image],  # noqa: S607
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return result.stdout.strip() or None


def pin_local_images(deployment: Deployment) -> Deployment:
    """Replace the tag of every local image with its current digest.

    Args:
        deployment (Deployment): Services as build_deployment describes them.

    Returns:
        Deployment: The same services with pinned images, and a note for each image that is missing.
    """
    tagged = {service.image for service in deployment.services if service.local_image and "@" not in service.image}
    digests = {image: local_digest(image) for image in sorted(tagged)}
    notes = tuple(
        f"image {image} is not on this machine yet. Build it, then run bind again."
        for image, digest in digests.items()
        if digest is None
    )
    services = tuple(
        replace(service, image=f"{_without_tag(service.image)}@{digest}")
        if service.local_image and (digest := digests.get(service.image))
        else service
        for service in deployment.services
    )
    return replace(deployment, services=services, notes=deployment.notes + notes)


def _without_tag(image: str) -> str:
    """Drop the tag from an image reference.

    Args:
        image (str): Reference such as localhost:5000/lychd:latest.

    Returns:
        str: The reference without its tag. A registry port stays.
    """
    path, slash, name = image.rpartition("/")
    return f"{path}{slash}{name.partition(':')[0]}"
