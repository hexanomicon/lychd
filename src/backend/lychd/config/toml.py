"""Write settings and runes as TOML.

render_toml turns a validated model into a commented TOML document. render_template documents a
schema's defaults for the operator to edit. edit_paths changes lists of paths in an existing document.
staged_toml validates a proposed file before replacing the target atomically.
"""

from collections.abc import Generator, Mapping, Sequence
from contextlib import ExitStack, contextmanager
from inspect import cleandoc
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import TypeGuard, cast

import tomlkit
from pydantic import BaseModel
from pydantic_core import to_jsonable_python
from tomlkit.container import Container
from tomlkit.items import AoT, Comment, Table


def render_toml(model: BaseModel) -> str:
    """Render a model as TOML with each setting's description as a comment above it.

    Settings come before tables, as TOML requires. A model field becomes a table and a list of
    models becomes an array of tables. A field set to None is written as a commented-out key, since
    TOML has no null. A setting that was never given is commented out with its default, because the
    presence of some settings has a meaning, such as enabling PostgreSQL. Fields marked `exclude=True`,
    such as secrets, are left out.

    Args:
        model (BaseModel): Validated settings or rune. Render a default instance to document every default.

    Returns:
        str: TOML text that validates back into an equal model with the same settings given.
    """
    document = tomlkit.document()
    _add_fields(document, model)
    return tomlkit.dumps(document)


def render_template(schema: type[BaseModel], given: Mapping[str, object] | None = None) -> str:
    """Render a schema as an editable TOML document, with every setting that is not given commented out.

    Commented defaults keep following the release, and settings whose presence has a meaning, such as
    the database connection fields, stay unset. Required settings are marked, since they have no default.

    Args:
        schema (type[BaseModel]): Settings document or rune schema.
        given (Mapping[str, object] | None): Settings to write as active values, nested like the tables,
            or None to comment out every setting.

    Returns:
        str: TOML text with a description and default per setting. Fields marked `exclude=True` are left out.
    """
    document = tomlkit.document()
    _add_template(document, schema, given or {})
    return tomlkit.dumps(document)


def _add_template(target: Container | Table, schema: type[BaseModel], given: Mapping[str, object]) -> None:
    """Add a schema's settings, then its tables, to a TOML container.

    Args:
        target (Container | Table): Document or table that receives the comments.
        schema (type[BaseModel]): Model class whose non-excluded fields are described.
        given (Mapping[str, object]): Active values by field name. Other settings are commented out.
    """
    tables: list[tuple[str, type[BaseModel], str]] = []
    for name, field in schema.model_fields.items():
        if field.exclude:
            continue
        if isinstance(field.annotation, type) and issubclass(field.annotation, BaseModel):
            tables.append((name, field.annotation, field.description or _summary(field.annotation)))
            continue
        required = field.is_required()
        default: object = None if required else to_jsonable_python(field.get_default(call_default_factory=True))
        target.add(tomlkit.comment(f"{'Required. ' if required else ''}{field.description or ''}".rstrip()))
        if name in given:
            target.add(name, given[name])
        else:
            target.add(_commented(name, default))
        target.add(tomlkit.nl())
    for name, nested, summary in tables:
        table = tomlkit.table()
        table.add(tomlkit.comment(summary))
        table.add(tomlkit.nl())
        _add_template(table, nested, cast("Mapping[str, object]", given.get(name, {})))
        target.add(name, table)


def _add_fields(target: Container | Table, model: BaseModel) -> None:
    """Add a model's settings, then its tables, to a TOML container.

    Args:
        target (Container | Table): Document or table that receives the fields.
        model (BaseModel): Model whose non-excluded fields are written.
    """
    values = model.model_dump(mode="json")
    fields = {name: field for name, field in type(model).model_fields.items() if name in values}
    nested: list[str] = []
    for name, field in fields.items():
        value: object = getattr(model, name)
        if isinstance(value, BaseModel) or _is_model_list(value):
            nested.append(name)
            continue
        if field.description:
            target.add(tomlkit.comment(field.description))
        if values[name] is None or name not in model.model_fields_set:
            target.add(_commented(name, values[name]))
        else:
            target.add(name, values[name])

    for name in nested:
        value = getattr(model, name)
        description = fields[name].description
        if isinstance(value, BaseModel):
            table = tomlkit.table()
            if summary := description or _summary(type(value)):
                table.add(tomlkit.comment(summary))
                table.add(tomlkit.nl())
            _add_fields(table, value)
            target.add(name, table)
            continue
        tables: list[Table] = []
        for item in cast("Sequence[BaseModel]", value):
            table = tomlkit.table()
            _add_fields(table, item)
            tables.append(table)
        if description:
            target.add(tomlkit.comment(description))
        target.add(name, AoT(tables))


def _commented(name: str, value: object) -> Comment:
    """Show a setting that is not given, without giving it.

    Args:
        name (str): Setting name.
        value (object): Default to show, or None if there is none.

    Returns:
        Comment: The setting as a TOML comment.
    """
    return tomlkit.comment(f"{name} =" if value is None else f"{name} = {tomlkit.item(value).as_string()}")


def _is_model_list(value: object) -> TypeGuard[Sequence[BaseModel]]:
    """Check whether a value is a non-empty list or tuple of models.

    Args:
        value (object): Field value to inspect.

    Returns:
        TypeGuard[Sequence[BaseModel]]: True if it should be written as an array of tables.
    """
    if not isinstance(value, (list, tuple)):
        return False
    items = cast("Sequence[object]", value)
    return bool(items) and all(isinstance(item, BaseModel) for item in items)


def _summary(model: type[BaseModel]) -> str:
    """Use the first line of a model's docstring as its table comment.

    Args:
        model (type[BaseModel]): Model class rendered as a table.

    Returns:
        str: The docstring's summary line, or an empty string without a docstring.
    """
    return cleandoc(model.__doc__ or "").partition("\n")[0]


def edit_paths(toml_text: str, table: str, lists: Mapping[str, Sequence[Path]]) -> str:
    """Change lists of paths in a TOML table and keep the rest of the document, including comments.

    Args:
        toml_text (str): Valid TOML document. The table and its lists may be missing.
        table (str): Name of the top-level table.
        lists (Mapping[str, Sequence[Path]]): Paths that each list should hold.

    Returns:
        str: The edited document, or the same text if the lists already hold these paths.
    """
    document = tomlkit.parse(toml_text)
    tables = cast("dict[str, dict[str, list[str]]]", document)
    for name, wanted in lists.items():
        existing = tables.get(table, {}).get(name)
        if existing is None:
            if wanted:
                tables.setdefault(table, {})[name] = [str(path) for path in wanted]
            continue
        # Remove and append single items, because a new list would lose the comments between them.
        for index in reversed(range(len(existing))):
            if Path(existing[index]) not in wanted:
                del existing[index]
        kept = {Path(item) for item in existing}
        for path in wanted:
            if path not in kept:
                existing.append(str(path))
    return tomlkit.dumps(document)


@contextmanager
def staged_toml(target: Path, toml_text: str) -> Generator[Path]:
    """Stage UTF-8 TOML and replace the target when the caller's block succeeds.

    Args:
        target (Path): Destination file. Missing parent directories are created.
        toml_text (str): Complete document to write verbatim.

    Yields:
        Path: Closed temporary file beside the target, available for validation.

    Raises:
        OSError: The directory, temporary file, or destination cannot be written.
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    with ExitStack() as cleanup:
        with NamedTemporaryFile(dir=target.parent, prefix=f".{target.name}.", delete=False) as temporary:
            staged = Path(temporary.name)
            cleanup.callback(staged.unlink, missing_ok=True)
            temporary.write(toml_text.encode("utf-8"))

        yield staged
        staged.replace(target)
