"""Verify that credentials are read from mounted files without leaking their values."""

from pathlib import Path

import pytest

from lychd.config.secret_files import MAX_SECRET_BYTES, MissingSecretError, SecretFileError, read_secret_file


@pytest.mark.unit
def test_reads_the_file_and_drops_one_final_line_break(tmp_path: Path) -> None:
    """Return the stored value without the newline that editors and `echo` add."""
    (tmp_path / "lychd_db_runtime_password").write_bytes(b"s3cret value\n")

    assert read_secret_file("lychd_db_runtime_password", tmp_path) == "s3cret value"


@pytest.mark.unit
def test_keeps_inner_and_extra_whitespace(tmp_path: Path) -> None:
    """Remove only one final line break, so a password may end in a space."""
    (tmp_path / "key").write_bytes(b" a b \n\n")

    assert read_secret_file("key", tmp_path) == " a b \n"


@pytest.mark.unit
def test_missing_file_names_the_path_and_not_a_value(tmp_path: Path) -> None:
    """Explain which file is missing so the operator can create the secret."""
    with pytest.raises(MissingSecretError, match="missing") as error:
        read_secret_file("lychd_app_secret_key", tmp_path)

    assert str(tmp_path / "lychd_app_secret_key") in str(error.value)


@pytest.mark.unit
def test_a_missing_file_is_told_apart_from_an_unusable_one(tmp_path: Path) -> None:
    """Raise the missing error only when nothing has the name, so that a caller can do without it."""
    (tmp_path / "empty").write_bytes(b"")
    (tmp_path / "folder").mkdir()

    for name in ("empty", "folder"):
        with pytest.raises(SecretFileError) as error:
            read_secret_file(name, tmp_path)
        assert not isinstance(error.value, MissingSecretError)


@pytest.mark.unit
def test_directory_is_not_a_secret(tmp_path: Path) -> None:
    """Refuse a folder that has the secret's name."""
    (tmp_path / "key").mkdir()

    with pytest.raises(SecretFileError, match="regular file"):
        read_secret_file("key", tmp_path)


@pytest.mark.unit
@pytest.mark.parametrize("content", [b"", b"\n", b"\r\n"])
def test_empty_secret_is_refused(tmp_path: Path, content: bytes) -> None:
    """Refuse a file that holds no credential."""
    (tmp_path / "key").write_bytes(content)

    with pytest.raises(SecretFileError, match="empty"):
        read_secret_file("key", tmp_path)


@pytest.mark.unit
def test_invalid_utf8_error_does_not_echo_the_bytes(tmp_path: Path) -> None:
    """Report the encoding problem without printing the file's content."""
    (tmp_path / "key").write_bytes(b"\xff\xfehunter2")

    with pytest.raises(SecretFileError, match="UTF-8") as error:
        read_secret_file("key", tmp_path)

    assert "hunter2" not in str(error.value)


@pytest.mark.unit
def test_oversized_file_is_refused(tmp_path: Path) -> None:
    """Refuse a file that is far larger than any credential."""
    (tmp_path / "key").write_bytes(b"x" * (MAX_SECRET_BYTES + 1))

    with pytest.raises(SecretFileError, match="larger"):
        read_secret_file("key", tmp_path)


@pytest.mark.unit
@pytest.mark.parametrize("name", ["", ".", "..", "../key", "a/b", "a\\b"])
def test_name_must_be_a_plain_file_name(tmp_path: Path, name: str) -> None:
    """Refuse a name that could reach outside the secrets folder."""
    with pytest.raises(SecretFileError, match="plain file name"):
        read_secret_file(name, tmp_path)
