"""Check field values reserved by settings and rune declarations in one installation."""

from collections import defaultdict
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache
from inspect import isabstract
from typing import Annotated, Any, Literal, cast, get_args, get_origin

from pydantic import BaseModel


@dataclass(frozen=True)
class Unique:
    """Reserve a validated int or str within a group. None leaves the reservation unset.

    Attributes:
        group (str): Reservation group shared by fields with the same purpose.
    """

    group: str


HOST_PORT = Unique("host-tcp-port")
ANIMATOR_NAME = Unique("animator-name")


def validate_unique_fields(documents: Mapping[str, BaseModel]) -> None:
    """Check all marked values in one set of validated declarations, including defaults.

    Args:
        documents (Mapping[str, BaseModel]): Current settings and runes keyed by source name.

    Raises:
        ValueError: Lists all fields that share a reservation in the same group.
        TypeError: A marked value is neither a plain int nor a plain str.
    """
    owners: defaultdict[tuple[str, int | str], list[str]] = defaultdict(list)
    for source, document in documents.items():
        for group, value, path in _reservations(document, source):
            if type(value) is not int and type(value) is not str:
                message = f"Unique field {path} must contain an int or str, got {type(value).__name__}"
                raise TypeError(message)
            owners[group, value].append(path)

    conflicts = [
        f"Duplicate {group} reservation at {', '.join(paths)}" for (group, _), paths in owners.items() if len(paths) > 1
    ]
    if conflicts:
        raise ValueError("\n".join(conflicts))


@lru_cache
def _reservation_fields(model: type[BaseModel]) -> dict[str, tuple[str, ...]]:
    """Find marked fields and fields that can lead to nested models.

    Args:
        model (type[BaseModel]): Concrete Pydantic model class.

    Returns:
        dict[str, tuple[str, ...]]: Reservation groups by field. An empty tuple marks a field to descend into.
    """
    fields: dict[str, tuple[str, ...]] = {}
    for name, field in model.model_fields.items():
        groups = tuple(marker.group for marker in field.metadata if isinstance(marker, Unique))
        if groups or _may_contain_model(field.annotation):
            fields[name] = groups
    return fields


def _may_contain_model(annotation: object) -> bool:
    """Check whether a field's validated value could contain a model.

    Args:
        annotation (object): Declared field type or a member of a container or union.

    Returns:
        bool: True for models, possible containers of models, and open-ended annotations.
    """
    origin = get_origin(annotation)
    if origin is Literal:
        return False
    args = get_args(annotation)
    if origin is Annotated:
        return _may_contain_model(args[0])
    if args:
        return any(_may_contain_model(arg) for arg in args if arg is not Ellipsis)
    if annotation is object or annotation is Any or isabstract(annotation):
        return True
    return not isinstance(annotation, type) or issubclass(annotation, (BaseModel, dict, list, tuple))


def _reservations(value: object, path: str) -> Iterator[tuple[str, object, str]]:
    """Find reservations in validated models, including TOML tables and arrays of tables.

    Args:
        value (object): Validated field value or document root.
        path (str): Source name and field path for diagnostics.

    Yields:
        tuple[str, object, str]: Group, reserved value, and the field that owns it.
    """
    if isinstance(value, BaseModel):
        for name, groups in _reservation_fields(type(value)).items():
            item: object = getattr(value, name)
            if item is None:
                continue
            field_path = f"{path}.{name}"
            if groups:
                for group in groups:
                    yield group, item, field_path
            else:
                yield from _reservations(item, field_path)
    elif isinstance(value, (list, tuple)):
        for index, item in enumerate(cast("Sequence[object]", value)):
            yield from _reservations(item, f"{path}[{index}]")
    elif isinstance(value, dict):
        for key, item in cast("dict[str, object]", value).items():
            yield from _reservations(item, f"{path}[{key!r}]")
