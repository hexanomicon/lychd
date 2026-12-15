"""Mark reserved fields with Unique and check their values with validate_unique_fields."""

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


def validate_unique_fields(documents: BaseModel | Mapping[str, BaseModel]) -> None:
    """Check all marked values in one set of validated declarations, including defaults.

    Args:
        documents (BaseModel | Mapping[str, BaseModel]): One model, or several models keyed by source name.

    Raises:
        ValueError: Lists all fields that share a reservation in the same group.
        TypeError: A marked value is neither a plain int nor a plain str.
    """
    named_documents = (("", documents),) if isinstance(documents, BaseModel) else documents.items()
    owners: defaultdict[tuple[str, int | str], list[str]] = defaultdict(list)
    for source, document in named_documents:
        for group, value, path in _iter_reservations(document, source):
            owners[group, value].append(path)

    conflicts = [
        f"Duplicate {group} reservation at {', '.join(paths)}" for (group, _), paths in owners.items() if len(paths) > 1
    ]
    if conflicts:
        raise ValueError("\n".join(conflicts))


def _iter_reservations(value: object, path: str) -> Iterator[tuple[str, int | str, str]]:
    """Walk validated models and collect the reservations they declare.

    Args:
        value (object): Validated field value or document root.
        path (str): Source name and field path for diagnostics.

    Yields:
        tuple[str, int | str, str]: Group, reserved value, and the field that owns it.

    Raises:
        TypeError: A marked field contains a value other than int, str, or None.
    """
    if isinstance(value, BaseModel):
        for name, groups in _reservation_fields(type(value)).items():
            item: object = getattr(value, name)
            if item is None:
                continue

            field_path = f"{path}.{name}" if path else name
            if not groups:
                yield from _iter_reservations(item, field_path)
                continue

            if type(item) is not int and type(item) is not str:
                message = f"Unique field {field_path} must contain an int or str, got {type(item).__name__}"
                raise TypeError(message)
            yield from ((group, item, field_path) for group in groups)
    elif isinstance(value, (list, tuple)):
        for index, item in enumerate(cast("Sequence[object]", value)):
            yield from _iter_reservations(item, f"{path}[{index}]")
    elif isinstance(value, dict):
        for key, item in cast("dict[object, object]", value).items():
            yield from _iter_reservations(item, f"{path}[{key!r}]")


@lru_cache
def _reservation_fields(model: type[BaseModel]) -> dict[str, tuple[str, ...]]:
    """Find marked fields and fields that can lead to nested models.

    Args:
        model (type[BaseModel]): Concrete Pydantic model class.

    Returns:
        dict[str, tuple[str, ...]]: Reservation groups by field. An empty tuple means to descend into the field.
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

    arguments = get_args(annotation)
    if origin is Annotated:
        return _may_contain_model(arguments[0])
    if arguments:
        return any(_may_contain_model(argument) for argument in arguments if argument is not Ellipsis)
    if annotation is object or annotation is Any or isabstract(annotation):
        return True
    return not isinstance(annotation, type) or issubclass(annotation, (BaseModel, dict, list, tuple))
