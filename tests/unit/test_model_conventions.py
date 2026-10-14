"""Tests for the shared model conventions.

Covers the strict base model (ADR-0016 C1 and C2; ADR-0018 section V), the
non-empty string type (ADR-0016 section 4) and the shared UTC timestamp type
(ADR-0016 T1; ADR-0018 section V, amendment of 2026-10-14).

Rejection tests start from a valid baseline record and change one value. Each
group has a control showing that the unchanged baseline is accepted.
"""

import json
import re
from datetime import UTC, datetime, timedelta, timezone, tzinfo

import pytest
from pydantic import ValidationError
from pydantic.json_schema import JsonSchemaMode
from pydantic_core import PydanticSerializationError

from tracehound.models.conventions import NonEmptyStr, RecordModel, UtcTimestamp

# The accepted text form, copied from ADR-0018 section V. A literal, so that
# the expectation does not reuse the code under test.
ADR_PATTERN = (
    r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"\.([0-9]{3}|[0-9]{6})(Z|\+00:00)$"
)

BASELINE_TEXT = "2026-10-05T10:02:11.450Z"
BASELINE_VALUE = datetime(2026, 10, 5, 10, 2, 11, 450000, tzinfo=UTC)
PLUS_TWO = timezone(timedelta(hours=2))
MINUS_FIVE = timezone(timedelta(hours=-5))


class Stamped(RecordModel):
    """Test-only record with one timestamp field."""

    ts: UtcTimestamp


class Counted(RecordModel):
    """Test-only record with one integer field."""

    count: int


class Named(RecordModel):
    """Test-only record with one non-empty string field."""

    name: NonEmptyStr


class ZeroOffset(tzinfo):
    """A zero-offset time zone that is not ``datetime.timezone.utc``."""

    def utcoffset(self, dt: datetime | None) -> timedelta:
        return timedelta(0)

    def dst(self, dt: datetime | None) -> timedelta:
        return timedelta(0)

    def tzname(self, dt: datetime | None) -> str:
        return "ZERO"


class UnknownOffset(tzinfo):
    """A time zone with no offset; Python treats its datetimes as naive."""

    def utcoffset(self, dt: datetime | None) -> None:
        return None

    def dst(self, dt: datetime | None) -> None:
        return None

    def tzname(self, dt: datetime | None) -> None:
        return None


def utc(
    year: int,
    month: int,
    day: int,
    hour: int,
    minute: int,
    second: int,
    microsecond: int,
) -> datetime:
    """A UTC datetime from its parts, for hand-derived expectations."""
    return datetime(year, month, day, hour, minute, second, microsecond, tzinfo=UTC)


def stamped_json(value: object) -> str:
    """A Stamped record as JSON text, with ``value`` as its timestamp."""
    return json.dumps({"ts": value})


def written_ts(record: Stamped) -> object:
    """The timestamp as it appears in the record's JSON output."""
    return json.loads(record.model_dump_json())["ts"]


def assert_rejected_at(
    excinfo: pytest.ExceptionInfo[ValidationError], field: str
) -> None:
    """There is at least one error, and every error is located at ``field``."""
    errors = excinfo.value.errors()
    assert errors
    assert all(error["loc"][0] == field for error in errors)


# Accepted JSON text: (input, parsed value, written text), derived by hand.
ACCEPTED = [
    pytest.param(
        "2026-10-05T10:02:11.450Z",
        utc(2026, 10, 5, 10, 2, 11, 450000),
        "2026-10-05T10:02:11.450Z",
        id="A1-section31-example",
    ),
    pytest.param(
        "2026-10-05T10:05:38.900Z",
        utc(2026, 10, 5, 10, 5, 38, 900000),
        "2026-10-05T10:05:38.900Z",
        id="A2-section22-start",
    ),
    pytest.param(
        "2026-10-05T10:05:49.400Z",
        utc(2026, 10, 5, 10, 5, 49, 400000),
        "2026-10-05T10:05:49.400Z",
        id="A2-section22-end",
    ),
    pytest.param(
        "2026-10-05T10:05:41.212Z",
        utc(2026, 10, 5, 10, 5, 41, 212000),
        "2026-10-05T10:05:41.212Z",
        id="A2-section18-timeline",
    ),
    pytest.param(
        "2026-10-05T10:02:11.450+00:00",
        utc(2026, 10, 5, 10, 2, 11, 450000),
        "2026-10-05T10:02:11.450Z",
        id="A3-plus-zero-offset",
    ),
    pytest.param(
        "2026-10-05T10:02:11.450123Z",
        utc(2026, 10, 5, 10, 2, 11, 450123),
        "2026-10-05T10:02:11.450123Z",
        id="A4-microseconds",
    ),
    pytest.param(
        "2026-10-05T10:02:11.450123+00:00",
        utc(2026, 10, 5, 10, 2, 11, 450123),
        "2026-10-05T10:02:11.450123Z",
        id="A5-microseconds-plus-zero-offset",
    ),
    pytest.param(
        "2026-10-05T10:02:11.450000Z",
        utc(2026, 10, 5, 10, 2, 11, 450000),
        "2026-10-05T10:02:11.450Z",
        id="A6-six-digits-millisecond-value",
    ),
    pytest.param(
        "2026-10-05T10:02:11.000000Z",
        utc(2026, 10, 5, 10, 2, 11, 0),
        "2026-10-05T10:02:11.000Z",
        id="A7-six-zero-digits",
    ),
    pytest.param(
        "2026-10-05T10:02:11.000Z",
        utc(2026, 10, 5, 10, 2, 11, 0),
        "2026-10-05T10:02:11.000Z",
        id="A8-three-zero-digits",
    ),
    pytest.param(
        "2026-10-05T10:02:11.000001Z",
        utc(2026, 10, 5, 10, 2, 11, 1),
        "2026-10-05T10:02:11.000001Z",
        id="A9-smallest-microsecond",
    ),
    pytest.param(
        "2026-10-05T10:02:11.450100Z",
        utc(2026, 10, 5, 10, 2, 11, 450100),
        "2026-10-05T10:02:11.450100Z",
        id="A10-trailing-zero-microseconds",
    ),
    pytest.param(
        "2028-02-29T00:00:00.000Z",
        utc(2028, 2, 29, 0, 0, 0, 0),
        "2028-02-29T00:00:00.000Z",
        id="A11-leap-day",
    ),
    pytest.param(
        "0999-01-01T00:00:00.000Z",
        utc(999, 1, 1, 0, 0, 0, 0),
        "0999-01-01T00:00:00.000Z",
        id="A12-year-before-1000",
    ),
]

# Rejected JSON values that are not strings.
NON_STRING_REJECTED = [
    pytest.param(1728122531, id="B1-integer"),
    pytest.param(1728122531.45, id="B1-float"),
    pytest.param(True, id="B1-true"),
]

# Rejected strings whose text form is not the accepted form.
TEXT_FORM_REJECTED = [
    pytest.param("1728122531", id="B2-numeric-string"),
    pytest.param("1728122531.45", id="B2-numeric-string-with-fraction"),
    pytest.param("2026-10-05T10:02:11Z", id="B3-no-fraction"),
    pytest.param("2026-10-05T10:02:11.4Z", id="B3-one-digit"),
    pytest.param("2026-10-05T10:02:11.45Z", id="B3-two-digits"),
    pytest.param("2026-10-05T10:02:11.4501Z", id="B3-four-digits"),
    pytest.param("2026-10-05T10:02:11.45012Z", id="B3-five-digits"),
    pytest.param("2026-10-05T10:02:11.4501234Z", id="B3-seven-digits"),
    pytest.param("2026-10-05T10:02:11.450123456Z", id="B3-nine-digits"),
    pytest.param("2026-10-05t10:02:11.450Z", id="B4-lowercase-t"),
    pytest.param("2026-10-05T10:02:11.450z", id="B4-lowercase-z"),
    pytest.param("2026-10-05 10:02:11.450Z", id="B4-space-separator"),
    pytest.param("2026-10-05T10:02Z", id="B5-no-seconds"),
    pytest.param("2026-10-05", id="B5-date-only"),
    pytest.param("2026-10-05T10:02:11.450+02:00", id="B6-plus-two-hours"),
    pytest.param("2026-10-05T10:02:11.450-05:00", id="B6-minus-five-hours"),
    pytest.param("2026-10-05T10:02:11.450+00:30", id="B6-plus-thirty-minutes"),
    pytest.param("2026-10-05T10:02:11.450", id="B6-no-offset"),
    pytest.param("2026-10-05T10:02:11.450-00:00", id="B6b-minus-zero"),
    pytest.param("2026-10-05T10:02:11.450+0000", id="B6b-no-colon"),
    pytest.param("2026-10-05T10:02:11.450+00", id="B6b-hours-only"),
    pytest.param("20261005T100211.450Z", id="B7-basic-format"),
    pytest.param("2026-10-05T10:02:11,450Z", id="B7-comma-decimal"),
    pytest.param(" 2026-10-05T10:02:11.450Z", id="B8-leading-space"),
    pytest.param("2026-10-05T10:02:11.450Z ", id="B8-trailing-space"),
    pytest.param("2026-10-05T10:02:11.450Z\n", id="B8-trailing-newline"),
    pytest.param("\t2026-10-05T10:02:11.450Z", id="B8-leading-tab"),
    pytest.param(chr(0x0662) + "026-10-05T10:02:11.450Z", id="B9-arabic-indic-digit"),
    pytest.param(chr(0xFF12) + "026-10-05T10:02:11.450Z", id="B9-fullwidth-digit"),
    pytest.param("2026-10-05T10:02:11.450" + chr(0xFF3A), id="B9-fullwidth-z"),
]

# Rejected strings in the accepted form that are not valid dates or times.
CALENDAR_REJECTED = [
    pytest.param("2026-13-05T10:02:11.450Z", id="B10-month-13"),
    pytest.param("2026-00-05T10:02:11.450Z", id="B10-month-00"),
    pytest.param("2026-02-30T10:02:11.450Z", id="B10-february-30"),
    pytest.param("2026-02-29T10:02:11.450Z", id="B10-february-29-non-leap"),
    pytest.param("2026-10-05T24:00:00.000Z", id="B10-hour-24"),
    pytest.param("2026-10-05T10:60:11.000Z", id="B10-minute-60"),
    pytest.param("2026-10-05T10:02:60.000Z", id="B10-second-60"),
    pytest.param("0000-01-01T00:00:00.000Z", id="B11-year-0000"),
]

# Zero-offset time zones accepted in Python-object mode.
ZERO_OFFSET_ZONES = [
    pytest.param(UTC, id="C1-timezone-utc"),
    pytest.param(timezone(timedelta(0), "GMT"), id="C2-named-zero-offset"),
    pytest.param(ZeroOffset(), id="C3-custom-zero-offset"),
]

# Rejected Python-object values.
PYTHON_REJECTED = [
    pytest.param(datetime(2026, 10, 5, 10, 2, 11, 450000), id="C4-naive"),
    pytest.param(
        datetime(2026, 10, 5, 10, 2, 11, 450000, tzinfo=PLUS_TWO),
        id="C5-plus-two-hours",
    ),
    pytest.param(
        datetime(2026, 10, 5, 10, 2, 11, 450000, tzinfo=MINUS_FIVE),
        id="C5-minus-five-hours",
    ),
    pytest.param(
        datetime(2026, 10, 5, 10, 2, 11, 450000, tzinfo=UnknownOffset()),
        id="C6-offset-unknown",
    ),
    pytest.param(BASELINE_TEXT, id="C7-iso-string"),
    pytest.param(1728122531, id="C8-integer"),
    pytest.param(1728122531.45, id="C8-float"),
]

# Values assigned after validation that must not be written.
ASSIGNED_INVALID = [
    pytest.param(datetime(2026, 10, 5, 10, 2, 11, 450000), id="C11-naive"),
    pytest.param(
        datetime(2026, 10, 5, 10, 2, 11, 450000, tzinfo=PLUS_TWO),
        id="C11-plus-two-hours",
    ),
]


# Timestamps in JSON input


def test_baseline_json_record_is_accepted() -> None:
    record = Stamped.model_validate_json(stamped_json(BASELINE_TEXT))
    assert record.ts == BASELINE_VALUE


@pytest.mark.parametrize(("text", "value", "written"), ACCEPTED)
def test_timestamp_json_text_is_accepted(
    text: str, value: datetime, written: str
) -> None:
    record = Stamped.model_validate_json(stamped_json(text))
    assert record.ts == value
    assert record.ts.utcoffset() == timedelta(0)


@pytest.mark.parametrize(("text", "value", "written"), ACCEPTED)
def test_timestamp_is_written_in_canonical_form(
    text: str, value: datetime, written: str
) -> None:
    record = Stamped.model_validate_json(stamped_json(text))
    assert written_ts(record) == written


@pytest.mark.parametrize(("text", "value", "written"), ACCEPTED)
def test_written_timestamp_validates_to_same_value(
    text: str, value: datetime, written: str
) -> None:
    first = Stamped.model_validate_json(stamped_json(text))
    output = first.model_dump_json()
    second = Stamped.model_validate_json(output)
    assert json.loads(output)["ts"] == written
    assert second.ts == first.ts
    assert second.ts.microsecond == value.microsecond
    assert second.model_dump_json() == output


@pytest.mark.parametrize(
    "value", NON_STRING_REJECTED + TEXT_FORM_REJECTED + CALENDAR_REJECTED
)
def test_timestamp_json_input_is_rejected(value: object) -> None:
    with pytest.raises(ValidationError) as excinfo:
        Stamped.model_validate_json(stamped_json(value))
    assert_rejected_at(excinfo, "ts")


# Timestamps in Python-object input


def test_baseline_python_record_is_accepted() -> None:
    record = Stamped.model_validate({"ts": BASELINE_VALUE})
    assert record.ts == BASELINE_VALUE


@pytest.mark.parametrize("zone", ZERO_OFFSET_ZONES)
def test_aware_zero_offset_datetime_is_accepted(zone: tzinfo) -> None:
    value = datetime(2026, 10, 5, 10, 2, 11, 450000, tzinfo=zone)
    record = Stamped.model_validate({"ts": value})
    assert record.ts == value


@pytest.mark.parametrize("value", PYTHON_REJECTED)
def test_timestamp_python_input_is_rejected(value: object) -> None:
    with pytest.raises(ValidationError) as excinfo:
        Stamped.model_validate({"ts": value})
    assert_rejected_at(excinfo, "ts")


@pytest.mark.parametrize("zone", ZERO_OFFSET_ZONES)
def test_python_datetime_is_written_in_canonical_form(zone: tzinfo) -> None:
    value = datetime(2026, 10, 5, 10, 2, 11, 450000, tzinfo=zone)
    output = Stamped(ts=value).model_dump_json()
    again = Stamped.model_validate_json(output)
    assert json.loads(output)["ts"] == "2026-10-05T10:02:11.450Z"
    assert again.ts == value
    assert again.ts.microsecond == 450000


@pytest.mark.parametrize("zone", ZERO_OFFSET_ZONES)
def test_python_mode_dump_keeps_datetime(zone: tzinfo) -> None:
    value = datetime(2026, 10, 5, 10, 2, 11, 450000, tzinfo=zone)
    record = Stamped(ts=value)
    dumped = record.model_dump()
    dumped_ts = dumped["ts"]
    assert isinstance(dumped_ts, datetime)
    assert dumped_ts == value
    assert dumped_ts.microsecond == 450000
    assert dumped_ts.utcoffset() == timedelta(0)
    assert Stamped.model_validate(dumped) == record


# Writing after assignment


def test_assignment_is_not_validated() -> None:
    record = Stamped(ts=BASELINE_VALUE)
    naive = datetime(2026, 10, 5, 10, 2, 11, 450000)
    record.ts = naive
    assert record.ts == naive


def test_baseline_record_is_written() -> None:
    assert written_ts(Stamped(ts=BASELINE_VALUE)) == BASELINE_TEXT


@pytest.mark.parametrize("assigned", ASSIGNED_INVALID)
def test_writing_refuses_unvalidated_assigned_value(assigned: datetime) -> None:
    record = Stamped(ts=BASELINE_VALUE)
    record.ts = assigned
    with pytest.raises(PydanticSerializationError):
        record.model_dump_json()


# Published JSON Schema of the timestamp type


def test_timestamp_schema_is_identical_in_both_modes() -> None:
    validation = Stamped.model_json_schema(mode="validation")
    serialization = Stamped.model_json_schema(mode="serialization")
    assert validation == serialization


@pytest.mark.parametrize("mode", ["validation", "serialization"])
def test_timestamp_schema_states_format_and_pattern(mode: JsonSchemaMode) -> None:
    schema = Stamped.model_json_schema(mode=mode)["properties"]["ts"]
    assert schema["type"] == "string"
    assert schema["format"] == "date-time"
    assert schema["pattern"] == ADR_PATTERN


@pytest.mark.parametrize(("text", "value", "written"), ACCEPTED)
def test_published_pattern_matches_accepted_text(
    text: str, value: datetime, written: str
) -> None:
    pattern = Stamped.model_json_schema()["properties"]["ts"]["pattern"]
    assert re.fullmatch(pattern, text) is not None


@pytest.mark.parametrize("text", TEXT_FORM_REJECTED)
def test_published_pattern_rejects_text_form_rejections(text: str) -> None:
    pattern = Stamped.model_json_schema()["properties"]["ts"]["pattern"]
    assert re.fullmatch(pattern, text) is None


# Non-empty strings


@pytest.mark.parametrize(
    "name",
    [pytest.param("x", id="one-character"), pytest.param(" ", id="whitespace")],
)
def test_non_empty_str_is_accepted(name: str) -> None:
    assert Named.model_validate_json(json.dumps({"name": name})).name == name
    assert Named.model_validate({"name": name}).name == name


def test_empty_str_is_rejected_in_json() -> None:
    with pytest.raises(ValidationError) as excinfo:
        Named.model_validate_json('{"name": ""}')
    assert_rejected_at(excinfo, "name")


def test_empty_str_is_rejected_in_python() -> None:
    with pytest.raises(ValidationError) as excinfo:
        Named.model_validate({"name": ""})
    assert_rejected_at(excinfo, "name")


# Strict base model


WRONG_TYPE_COUNTS = [
    pytest.param("10", id="numeric-string"),
    pytest.param(10.0, id="float"),
    pytest.param(True, id="boolean"),
]


def test_baseline_counted_record_is_accepted() -> None:
    assert Counted.model_validate_json('{"count": 10}').count == 10
    assert Counted.model_validate({"count": 10}).count == 10


@pytest.mark.parametrize("value", WRONG_TYPE_COUNTS)
def test_wrong_type_is_rejected_in_json(value: object) -> None:
    with pytest.raises(ValidationError) as excinfo:
        Counted.model_validate_json(json.dumps({"count": value}))
    assert_rejected_at(excinfo, "count")


@pytest.mark.parametrize("value", WRONG_TYPE_COUNTS)
def test_wrong_type_is_rejected_in_python(value: object) -> None:
    with pytest.raises(ValidationError) as excinfo:
        Counted.model_validate({"count": value})
    assert_rejected_at(excinfo, "count")


def test_unknown_field_is_rejected_in_json() -> None:
    with pytest.raises(ValidationError) as excinfo:
        Counted.model_validate_json('{"count": 10, "extra": 1}')
    assert_rejected_at(excinfo, "extra")


def test_unknown_field_is_rejected_in_python() -> None:
    with pytest.raises(ValidationError) as excinfo:
        Counted.model_validate({"count": 10, "extra": 1})
    assert_rejected_at(excinfo, "extra")


def test_record_is_mutable() -> None:
    record = Counted(count=10)
    record.count = 11
    assert record.count == 11
