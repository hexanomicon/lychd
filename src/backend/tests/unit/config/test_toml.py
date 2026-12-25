"""Verify that settings and runes render as commented TOML that validates back unchanged."""

import tomllib

import pytest
from pydantic import BaseModel, Field, SecretStr

from lychd.config.runes.animation import PortalConfig, SoulstoneConfig
from lychd.config.runes.base import RuneConfig
from lychd.config.settings import SettingsDocument
from lychd.config.toml import render_toml

DOCUMENTS: list[type[BaseModel]] = [SettingsDocument, SoulstoneConfig, PortalConfig]


def _undescribed(model: type[BaseModel], prefix: str) -> list[str]:
    """List written fields without a description, descending into nested models.

    Args:
        model (type[BaseModel]): Model class to inspect.
        prefix (str): Dotted path of the model, for messages.

    Returns:
        list[str]: Dotted paths of fields that would get no comment.
    """
    missing: list[str] = []
    for name, field in model.model_fields.items():
        if field.exclude:
            continue
        annotation = field.annotation
        if isinstance(annotation, type) and issubclass(annotation, BaseModel):
            missing.extend(_undescribed(annotation, f"{prefix}.{name}"))
        elif not field.description:
            missing.append(f"{prefix}.{name}")
    return missing


@pytest.mark.unit
@pytest.mark.parametrize("model", DOCUMENTS, ids=lambda model: model.__name__)
def test_every_setting_has_a_description(model: type[BaseModel]) -> None:
    """Give every written setting the description that becomes its TOML comment.

    Args:
        model (type[BaseModel]): Settings document or rune schema.
    """
    assert _undescribed(model, model.__name__) == []


@pytest.mark.unit
def test_default_settings_round_trip() -> None:
    """Render every default, with the descriptions as comments, and read back equal settings."""
    text = render_toml(SettingsDocument())

    loaded = SettingsDocument.model_validate(tomllib.loads(text))
    assert loaded == SettingsDocument()
    # Equality ignores which settings were given, but giving a connection setting enables PostgreSQL.
    assert not loaded.server.database.uses_connection_fields
    assert "# TCP port for Vessel's HTTP API on host loopback.\n# port = 7134\n" in text
    assert "[server.database]\n# PostgreSQL connection and pool settings" in text


@pytest.mark.unit
def test_rune_round_trip_comments_out_unset_values() -> None:
    """Write None as a commented-out key, since TOML has no null."""
    rune = SoulstoneConfig(name="qwen", image="example.org/llama@sha256:abc", args=["-m", "/models/q.gguf"])

    text = render_toml(rune)

    assert SoulstoneConfig.model_validate(tomllib.loads(text)) == rune
    assert "\n# port =\n" in text
    assert 'args = ["-m", "/models/q.gguf"]' in text


class _Secretive(RuneConfig):
    """Hold a secret that must never be written."""

    token: SecretStr | None = Field(default=None, exclude=True, description="Secret value.")
    label: str = Field(default="x", description="Visible value.")


@pytest.mark.unit
def test_excluded_fields_are_not_written() -> None:
    """Leave secrets marked exclude=True out of the document."""
    text = render_toml(_Secretive(token=SecretStr("hunter2")))

    assert "token" not in text
    assert "hunter2" not in text


class _Item(BaseModel):
    """One entry."""

    value: int = Field(description="Entry value.")


class _Holder(BaseModel):
    """Entries written as an array of tables."""

    items: list[_Item] = Field(description="Entries.")


@pytest.mark.unit
def test_model_lists_become_arrays_of_tables() -> None:
    """Write each model in a list as its own [[table]]."""
    holder = _Holder(items=[_Item(value=1), _Item(value=2)])

    text = render_toml(holder)

    assert text.count("[[items]]") == 2
    assert _Holder.model_validate(tomllib.loads(text)) == holder
