"""Verify that the CSRF key comes from its secret file and from nowhere else."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from lychd.config.components import build_csrf_config
from lychd.config.secret_files import SecretFileError
from lychd.config.server import WebSettings


@pytest.mark.unit
def test_csrf_uses_the_key_in_the_named_file(tmp_path: Path) -> None:
    """Read the key from the file that secret_key_secret names, and take the cookie options from the settings."""
    (tmp_path / "app_key").write_text("signing key\n", encoding="utf-8")
    settings = WebSettings(secret_key_secret="app_key", csrf_cookie_name="token", csrf_cookie_secure=True)  # noqa: S106 - The name of a secret file.

    config = build_csrf_config(settings, tmp_path)

    assert config is not None
    assert (config.secret, config.cookie_name, config.cookie_secure) == ("signing key", "token", True)


@pytest.mark.unit
def test_csrf_stays_off_without_a_key_file(tmp_path: Path) -> None:
    """Leave CSRF off for a Vessel that has no key file, as on a host or in a test."""
    assert build_csrf_config(WebSettings(), tmp_path) is None


@pytest.mark.unit
def test_csrf_refuses_an_unusable_key_file(tmp_path: Path) -> None:
    """Stop the start for an empty file instead of treating it as no key, which would silently drop CSRF."""
    (tmp_path / "lychd_app_secret_key").write_text("\n", encoding="utf-8")

    with pytest.raises(SecretFileError, match="empty"):
        build_csrf_config(WebSettings(), tmp_path)


@pytest.mark.unit
def test_the_key_in_the_settings_is_refused() -> None:
    """Refuse a key in the settings, say where it goes, and never print its value."""
    with pytest.raises(ValidationError, match=r"server\.web\.secret_key is not accepted") as error:
        WebSettings.model_validate({"secret_key": "hunter2"})

    assert "secret_key_secret" in str(error.value)
    assert "hunter2" not in str(error.value)


@pytest.mark.unit
def test_the_key_in_the_environment_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """Refuse SERVER__WEB__SECRET_KEY, which used to carry the key."""
    from lychd.config.settings import Settings

    monkeypatch.setenv("SERVER__WEB__SECRET_KEY", "hunter2")

    with pytest.raises(ValidationError, match="not accepted") as error:
        Settings()

    assert "hunter2" not in str(error.value)
