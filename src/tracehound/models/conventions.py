"""Conventions shared by every record model.

- ``RecordModel``: strict validation and no unknown fields (ADR-0016 C1 and
  C2; ADR-0018 section V).
- ``NonEmptyStr``: a non-empty string, used for IDs (ADR-0016 section 4).
- ``UtcTimestamp``: a UTC timestamp (ADR-0016 T1; ADR-0018 section V).
"""

import re
from datetime import datetime, timedelta
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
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
