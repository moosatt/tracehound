"""Conventions shared by every record model.

- ``RecordModel``: strict validation and no unknown fields (ADR-0016 C1 and
  C2; ADR-0018 section V).
- ``NonEmptyStr``: a non-empty string, used for IDs (ADR-0016 section 4).
- ``UtcTimestamp``: a UTC timestamp (ADR-0016 T1; ADR-0018 section V).
- ``OpenObject``: an open object whose values are JSON values, with no
  non-finite numbers (ADR-0016 section 2).
- ``validate_json_record``: reads one record from its JSON text and refuses
  repeated keys (ADR-0018 section V).
"""

import json
import math
import re
from datetime import datetime, timedelta
from typing import Annotated, TypeVar

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    JsonValue,
    PlainSerializer,
    StringConstraints,
    ValidationInfo,
    WithJsonSchema,
)

# The accepted text form of a timestamp in JSON input (ADR-0018 section V).
TIMESTAMP_PATTERN = (
    r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"\.([0-9]{3}|[0-9]{6})(Z|\+00:00)$"
)
_TIMESTAMP_TEXT = re.compile(TIMESTAMP_PATTERN)


class RecordModel(BaseModel):
    """Base of every record model.

    Validation is strict and unknown fields are rejected. Records are mutable
    and assignment is not validated; a timestamp is checked again when written.
    """

    model_config = ConfigDict(strict=True, extra="forbid")


NonEmptyStr = Annotated[str, StringConstraints(min_length=1)]


def _is_utc(value: datetime) -> bool:
    """The value is timezone-aware and its UTC offset is zero."""
    return value.utcoffset() == timedelta(0)


def _parse_json_text(value: object, info: ValidationInfo) -> object:
    """In JSON input, accept only the text form, and parse it."""
    if info.mode != "json":
        return value
    if not isinstance(value, str) or _TIMESTAMP_TEXT.fullmatch(value) is None:
        raise ValueError("timestamp text is not in the accepted form")
    return datetime.fromisoformat(value)


def _require_utc(value: datetime) -> datetime:
    """Reject a naive timestamp or one with a non-zero offset."""
    if not _is_utc(value):
        raise ValueError("timestamp is not timezone-aware with a zero UTC offset")
    return value


def _write_timestamp(value: datetime) -> str:
    """Millisecond digits, or microsecond digits when more precise, then Z."""
    if not _is_utc(value):
        raise ValueError("timestamp to write is not timezone-aware UTC")
    timespec = "milliseconds" if value.microsecond % 1000 == 0 else "microseconds"
    return value.replace(tzinfo=None).isoformat(timespec=timespec) + "Z"


UtcTimestamp = Annotated[
    datetime,
    BeforeValidator(_parse_json_text),
    AfterValidator(_require_utc),
    PlainSerializer(_write_timestamp, when_used="json"),
    WithJsonSchema(
        {"type": "string", "format": "date-time", "pattern": TIMESTAMP_PATTERN}
    ),
]


def _reject_non_finite(value: dict[str, JsonValue]) -> dict[str, JsonValue]:
    """Reject NaN, Infinity or -Infinity anywhere in an open object."""
    pending: list[JsonValue] = [value]
    while pending:
        item = pending.pop()
        if isinstance(item, float) and not math.isfinite(item):
            raise ValueError("open object contains a non-finite number")
        if isinstance(item, dict):
            pending.extend(item.values())
        elif isinstance(item, list):
            pending.extend(item)
    return value


OpenObject = Annotated[dict[str, JsonValue], AfterValidator(_reject_non_finite)]


class DuplicateKeyError(ValueError):
    """Record text repeats a key within one JSON object."""


class UnparseableRecordError(ValueError):
    """Record text that json.loads cannot parse; its exception is the cause."""


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Hook for json.loads: refuse a key repeated within one object."""
    seen: set[str] = set()
    for key, _ in pairs:
        if key in seen:
            raise DuplicateKeyError(f"JSON object repeats the key {key!r}")
        seen.add(key)
    return dict(pairs)


_Record = TypeVar("_Record", bound=RecordModel)


def validate_json_record(model: type[_Record], text: str) -> _Record:
    """Validate one record from its JSON text, refusing repeated keys.

    json.loads parses the text only to find a key repeated within one object,
    at any depth. The model then validates the same text in JSON mode. Text
    that json.loads cannot parse is refused and never passed to Pydantic's
    parser. Process-wide limits are left unchanged.
    """
    try:
        json.loads(text, object_pairs_hook=_reject_duplicate_keys)
    except DuplicateKeyError:
        raise
    except (ValueError, RecursionError) as exc:
        raise UnparseableRecordError("record text is not parseable JSON") from exc
    return model.model_validate_json(text)
