"""Verify reservations shared by settings and independently parsed rune documents."""

import re
from collections.abc import Iterator
from typing import Annotated, override
from unittest.mock import PropertyMock, patch

import pytest
from pydantic import BaseModel

from lychd.config.components.db import DatabaseSettings
from lychd.config.components.server import ServerSettings
from lychd.config.utils.unique import Unique, validate_unique_fields
from lychd.domain.animation.runes import PortalConfig, SoulstoneConfig


class Declaration(BaseModel):
    """Keep the original field type so the reservation check sees the supplied value."""

    identifier: Annotated[object, Unique("identifier")]


class FrozenService(BaseModel, frozen=True):
    """Provide a hashable object with a nested integer field."""

    port: int


@pytest.mark.unit
def test_integer_and_text_identifiers_are_distinct() -> None:
    """Reserve integer 1 and text "1" independently in the same group."""
    validate_unique_fields({"first": Declaration(identifier=1), "second": Declaration(identifier="1")})


@pytest.mark.unit
@pytest.mark.parametrize("value", [True, 1.0, FrozenService(port=7134)], ids=["bool", "float", "model"])
def test_unsupported_reservation_reports_its_field(value: object) -> None:
    """Reject the marked field even when its value is hashable.

    Args:
        value (object): Unsupported value preserved by the declaration.
    """
    with pytest.raises(TypeError, match=r"rune\.toml\.identifier"):
        validate_unique_fields({"rune.toml": Declaration(identifier=value)})


@pytest.mark.unit
def test_all_conflicting_local_ports_report_every_owner() -> None:
    """Include the default server port and report every rune sharing either listener."""
    server = ServerSettings()
    ports = {"alpha": server.port, "beta": 8123, "gamma": server.port, "delta": 8123, "unused": 8124}
    runes = {f"{name}.toml": SoulstoneConfig(name=name, port=port) for name, port in ports.items()}
    with pytest.raises(ValueError, match="Duplicate host-tcp-port") as error:
        validate_unique_fields({"lychd.toml": server, **runes})

    owners = [set(re.findall(r"[\w.-]+\.toml\.port\b", line)) for line in str(error.value).splitlines()]
    assert len(owners) == 2
    assert {"lychd.toml.port", "alpha.toml.port", "gamma.toml.port"} in owners
    assert {"beta.toml.port", "delta.toml.port"} in owners


@pytest.mark.unit
def test_unique_fields_are_discovered_once_across_runes() -> None:
    """Read the port declaration once and compare the current value of every rune."""

    class Rune(BaseModel):
        port: Annotated[int, Unique("host-tcp-port")]

    class FieldMetadata(list[object]):
        scans = 0

        @override
        def __iter__(self) -> Iterator[object]:
            """Count each scan of the field's metadata.

            Returns:
                Iterator[object]: The original Pydantic field metadata in declaration order.
            """
            self.scans += 1
            return super().__iter__()

    runes = {"alpha": Rune(port=8100), "beta": Rune(port=8101)}
    gamma = Rune(port=8101)
    field = Rune.model_fields["port"]
    metadata = FieldMetadata(field.metadata)
    field.metadata = metadata
    validate_unique_fields(runes)
    runes["gamma"] = gamma
    with pytest.raises(ValueError, match="Duplicate host-tcp-port") as error:
        validate_unique_fields(runes)

    assert metadata.scans <= 1
    assert "beta.port" in str(error.value)
    assert "gamma.port" in str(error.value)
    assert "alpha.port" not in str(error.value)


@pytest.mark.unit
def test_unmarked_scalar_fields_are_never_read() -> None:
    """Collect ports from both instances without reading either rune's description."""
    runes = {name: SoulstoneConfig(name=name, port=port) for name, port in (("alpha", 8123), ("beta", 8124))}
    with patch.object(SoulstoneConfig, "description", new_callable=PropertyMock, create=True) as description:
        validate_unique_fields(runes)
        description.assert_not_called()


@pytest.mark.unit
def test_remote_and_unspecified_ports_do_not_reserve_a_listener() -> None:
    """Allow a database connection and a remote provider to target an existing port."""
    port = 7134
    server = ServerSettings(port=port, database=DatabaseSettings(host="db.example", port=port))
    validate_unique_fields(
        {
            "lychd.toml": server,
            "first.toml": SoulstoneConfig(name="first"),
            "second.toml": SoulstoneConfig(name="second"),
            "remote.toml": PortalConfig.model_validate(
                {"name": "remote", "provider_name": "remote", "base_url": f"https://remote.example:{port}"}
            ),
        }
    )


@pytest.mark.unit
def test_marked_fields_match_by_group_in_nested_tables() -> None:
    """Compare differently named fields across documents while allowing equal values in different groups."""

    class Service(BaseModel):
        display_name: Annotated[str, Unique("service-name")]
        account_name: Annotated[str, Unique("account-name")]

    class Extension(BaseModel):
        services: dict[str, list[Service]]

    class Worker(BaseModel):
        name: Annotated[str, Unique("service-name")]

    value = Service(display_name="alpha", account_name="alpha")
    extension = Extension(services={"local": [value]})
    validate_unique_fields({"ext": extension})
    with pytest.raises(ValueError, match="Duplicate service-name") as error:
        validate_unique_fields({"ext": extension, "worker": Worker(name="alpha")})

    assert "ext.services['local'][0].display_name" in str(error.value)
    assert "worker.name" in str(error.value)
