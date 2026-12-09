"""Tests for the normalised event model (ADR-0009, schema version 1.0).

Every fixture and every JSON-mode case is read through validate_json_record
(ADR-0018 section V). Rejection cases start from a valid fixture with one
change; the unchanged fixtures are their controls. Each error must be located
at the field under test.
"""

import json
import math
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from tracehound.models.conventions import DuplicateKeyError, validate_json_record
from tracehound.models.event import NormalisedEvent, Process

FIXTURES = Path(__file__).parent.parent / "fixtures" / "event"
VALID = FIXTURES / "valid"
INVALID = FIXTURES / "invalid"

SECTION31 = "section31_process_access.json"
FALLBACK = "fallback_process_key.json"
VALID_FIXTURES = [SECTION31, FALLBACK]

FieldPath = tuple[str, ...]

# Each invalid fixture and where its error must be located (ADR-0018
# Consequences: the wrong-type cases of the probe).
INVALID_FIXTURES: dict[str, FieldPath] = {
    "event_code_float.json": ("event", "code"),
    "event_code_string.json": ("event", "code"),
    "event_code_true.json": ("event", "code"),
    "ts_utc_integer.json": ("ts_utc",),
    "ts_utc_numeric_string.json": ("ts_utc",),
}

# The top-level fields of ADR-0009 section 3.2, in table order.
TOP_LEVEL_FIELDS = [
    "run_id",
    "schema_version",
    "config_hash",
    "event_id",
    "ts_utc",
    "ts_original",
    "ts_precision",
    "host",
    "event",
    "user",
    "process",
    "target_process",
    "granted_access",
    "logon",
    "network",
    "file",
    "registry",
    "raw_ref",
    "source_event_id",
    "raw",
]

# Nested fields of ADR-0009 section 3.4 present in the section 31 fixture.
SECTION31_NESTED: list[FieldPath] = [
    ("event", "source"),
    ("event", "code"),
    ("event", "action"),
    ("user", "name"),
    ("user", "sid"),
    ("process", "guid"),
    ("process", "pid"),
    ("process", "start"),
    ("process", "name"),
    ("process", "executable"),
    ("process", "command_line"),
    ("process", "parent_guid"),
    ("target_process", "name"),
    ("target_process", "executable"),
    ("raw_ref", "file"),
    ("raw_ref", "record"),
]

# Nested fields of objects that are null in the section 31 fixture.
FALLBACK_NESTED: list[FieldPath] = [
    ("logon", "id"),
    ("logon", "type"),
    ("logon", "process_name"),
    ("logon", "authentication_package"),
    ("network", "source_ip"),
    ("network", "source_port"),
    ("network", "destination_ip"),
    ("network", "destination_port"),
    ("file", "path"),
    ("registry", "path"),
]

# EV4: every top-level key, and every key of a present nested object.
MISSING_KEYS = (
    [pytest.param(SECTION31, (field,), id=field) for field in TOP_LEVEL_FIELDS]
    + [pytest.param(SECTION31, path, id=".".join(path)) for path in SECTION31_NESTED]
    + [pytest.param(FALLBACK, path, id=".".join(path)) for path in FALLBACK_NESTED]
)

# EV5: nullable fields that are not null in the fixture named. process.guid
# is null in the fallback fixture, and process.pid and process.start are null
# in the section 31 fixture, so EV1 and EV13 cover them.
NULL_ACCEPTED = [
    pytest.param(SECTION31, ("user",), id="user"),
    pytest.param(SECTION31, ("process",), id="process"),
    pytest.param(SECTION31, ("target_process",), id="target_process"),
    pytest.param(SECTION31, ("granted_access",), id="granted_access"),
    pytest.param(SECTION31, ("user", "sid"), id="user.sid"),
    pytest.param(SECTION31, ("process", "parent_guid"), id="process.parent_guid"),
    pytest.param(FALLBACK, ("logon",), id="logon"),
    pytest.param(FALLBACK, ("network",), id="network"),
    pytest.param(FALLBACK, ("file",), id="file"),
    pytest.param(FALLBACK, ("registry",), id="registry"),
    pytest.param(FALLBACK, ("process", "executable"), id="process.executable"),
    pytest.param(FALLBACK, ("process", "command_line"), id="process.command_line"),
    pytest.param(
        FALLBACK, ("target_process", "executable"), id="target_process.executable"
    ),
    pytest.param(FALLBACK, ("logon", "type"), id="logon.type"),
    pytest.param(FALLBACK, ("logon", "process_name"), id="logon.process_name"),
    pytest.param(
        FALLBACK,
        ("logon", "authentication_package"),
        id="logon.authentication_package",
    ),
    pytest.param(FALLBACK, ("network", "source_ip"), id="network.source_ip"),
    pytest.param(FALLBACK, ("network", "source_port"), id="network.source_port"),
    pytest.param(FALLBACK, ("network", "destination_ip"), id="network.destination_ip"),
    pytest.param(
        FALLBACK, ("network", "destination_port"), id="network.destination_port"
    ),
]

# EV6: every field that may not be null.
NULL_REJECTED = [
    pytest.param(SECTION31, ("run_id",), id="run_id"),
    pytest.param(SECTION31, ("schema_version",), id="schema_version"),
    pytest.param(SECTION31, ("config_hash",), id="config_hash"),
    pytest.param(SECTION31, ("event_id",), id="event_id"),
    pytest.param(SECTION31, ("ts_utc",), id="ts_utc"),
    pytest.param(SECTION31, ("ts_original",), id="ts_original"),
    pytest.param(SECTION31, ("ts_precision",), id="ts_precision"),
    pytest.param(SECTION31, ("host",), id="host"),
    pytest.param(SECTION31, ("event",), id="event"),
    pytest.param(SECTION31, ("raw_ref",), id="raw_ref"),
    pytest.param(SECTION31, ("source_event_id",), id="source_event_id"),
    pytest.param(SECTION31, ("raw",), id="raw"),
    pytest.param(SECTION31, ("event", "source"), id="event.source"),
    pytest.param(SECTION31, ("event", "code"), id="event.code"),
    pytest.param(SECTION31, ("event", "action"), id="event.action"),
    pytest.param(SECTION31, ("user", "name"), id="user.name"),
    pytest.param(SECTION31, ("process", "name"), id="process.name"),
    pytest.param(SECTION31, ("target_process", "name"), id="target_process.name"),
    pytest.param(SECTION31, ("raw_ref", "file"), id="raw_ref.file"),
    pytest.param(SECTION31, ("raw_ref", "record"), id="raw_ref.record"),
    pytest.param(FALLBACK, ("logon", "id"), id="logon.id"),
    pytest.param(FALLBACK, ("file", "path"), id="file.path"),
    pytest.param(FALLBACK, ("registry", "path"), id="registry.path"),
]

# EV7: the event and each nested object, by the fixture where it is present.
OBJECTS = [
    pytest.param(SECTION31, (), id="top-level"),
    pytest.param(SECTION31, ("event",), id="event"),
    pytest.param(SECTION31, ("user",), id="user"),
    pytest.param(SECTION31, ("process",), id="process"),
    pytest.param(SECTION31, ("target_process",), id="target_process"),
    pytest.param(SECTION31, ("raw_ref",), id="raw_ref"),
    pytest.param(FALLBACK, ("logon",), id="logon"),
    pytest.param(FALLBACK, ("network",), id="network"),
    pytest.param(FALLBACK, ("file",), id="file"),
    pytest.param(FALLBACK, ("registry",), id="registry"),
]

# EV11: wrong types from the probe (ADR-0018 section V).
WRONG_TYPES = [
    pytest.param(SECTION31, ("raw_ref", "record"), "20871", id="raw_ref.record"),
    pytest.param(SECTION31, ("source_event_id",), "10", id="source_event_id"),
    pytest.param(SECTION31, ("process", "pid"), "4120", id="process.pid"),
    pytest.param(FALLBACK, ("network", "source_port"), "49712", id="port"),
]

# EV12: a +00:00 offset is accepted and written as Z.
PLUS_ZERO = [
    pytest.param(
        SECTION31,
        ("ts_utc",),
        "2026-10-05T10:02:11.450+00:00",
        "2026-10-05T10:02:11.450Z",
        id="ts_utc",
    ),
    pytest.param(
        FALLBACK,
        ("process", "start"),
        "2026-10-05T10:05:41.212345+00:00",
        "2026-10-05T10:05:41.212345Z",
        id="process.start",
    ),
]

# EV12: timestamp text that is not in the accepted form.
TIMESTAMP_REJECTED = [
    pytest.param(
        SECTION31, ("ts_utc",), "2026-10-05T10:02:11Z", id="ts_utc-no-fraction"
    ),
    pytest.param(SECTION31, ("ts_utc",), "1728122531", id="ts_utc-numeric-string"),
    pytest.param(
        FALLBACK, ("process", "start"), "2026-10-05T10:05:41Z", id="start-no-fraction"
    ),
    pytest.param(
        FALLBACK, ("process", "start"), "1728122531", id="start-numeric-string"
    ),
]

# EV15: raw values kept unchanged, including nulls at several depths.
RAW_VALUES = [
    pytest.param({"UtcTime": "2026-10-05 10:02:11.450"}, id="timestamp-like-string"),
    pytest.param({"Empty": None}, id="top-level-null"),
    pytest.param({"List": [1, None, "x"]}, id="null-in-list"),
    pytest.param({"Obj": {"k": None, "n": {"m": None}}}, id="null-in-nested-object"),
]

# EV18: a line of the section 31 fixture, and text inserted before it that
# repeats a key in the same object.
DUPLICATES = [
    pytest.param('  "host": "WS01",\n', '  "host": "WS01",\n', id="top-level-key"),
    pytest.param(
        '    "name": "alice",\n', '    "name": "alice",\n', id="key-in-nested-object"
    ),
    pytest.param('    "RuleName": "-"\n', '    "RuleName": "-",\n', id="key-in-raw"),
    pytest.param(
        '  "raw": {\n', '  "raw": {\n    "RuleName": "-"\n  },\n', id="raw-repeated"
    ),
]


def fixture_text(directory: Path, name: str) -> str:
    """A fixture's exact text: its bytes decoded as UTF-8, newlines unchanged."""
    return (directory / name).read_bytes().decode("utf-8")


def valid_data(name: str) -> dict[str, Any]:
    """A valid fixture parsed into plain JSON data; a fresh copy each call."""
    data: dict[str, Any] = json.loads(fixture_text(VALID, name))
    return data


def valid_record(name: str) -> NormalisedEvent:
    """A valid fixture read through the record reader."""
    return validate_json_record(NormalisedEvent, fixture_text(VALID, name))


def parent_of(data: dict[str, Any], path: FieldPath) -> dict[str, Any]:
    """The object that holds the last key of path."""
    parent = data
    for key in path[:-1]:
        parent = parent[key]
    return parent


def changed(name: str, path: FieldPath, value: object) -> str:
    """A valid fixture as JSON text, with the value at path set to value."""
    data = valid_data(name)
    parent_of(data, path)[path[-1]] = value
    return json.dumps(data)


def removed(name: str, path: FieldPath) -> str:
    """A valid fixture as JSON text, with the key at path removed."""
    data = valid_data(name)
    del parent_of(data, path)[path[-1]]
    return json.dumps(data)


def inserted_before(name: str, anchor: str, insert: str) -> str:
    """A valid fixture's text with insert placed before its one anchor line."""
    text = fixture_text(VALID, name)
    assert text.count(anchor) == 1
    return text.replace(anchor, insert + anchor)


def written(record: NormalisedEvent) -> dict[str, Any]:
    """The record's JSON output, parsed."""
    data: dict[str, Any] = json.loads(record.model_dump_json())
    return data


def python_input(record: NormalisedEvent, **changes: object) -> dict[str, object]:
    """A record's fields as Python input; nested records stay model instances."""
    return {**dict(record), **changes}


def assert_rejected_at(
    excinfo: pytest.ExceptionInfo[ValidationError], path: FieldPath
) -> None:
    """There is an error, and every error is located at path (prefix and loc[0])."""
    errors = excinfo.value.errors()
    assert errors
    for error in errors:
        assert error["loc"][0] == path[0]
        assert error["loc"][: len(path)] == path


def assert_json_rejected(text: str, path: FieldPath) -> None:
    """Reading the text raises ValidationError located at path."""
    with pytest.raises(ValidationError) as excinfo:
        validate_json_record(NormalisedEvent, text)
    assert_rejected_at(excinfo, path)


# Fixture coverage (U4)


def test_every_valid_fixture_is_tested() -> None:
    assert sorted(path.name for path in VALID.iterdir()) == sorted(VALID_FIXTURES)


def test_every_invalid_fixture_is_tested() -> None:
    assert sorted(path.name for path in INVALID.iterdir()) == sorted(INVALID_FIXTURES)


# EV1, EV2, EV3: fixtures


@pytest.mark.parametrize("name", VALID_FIXTURES)
def test_valid_fixture_is_accepted(name: str) -> None:
    assert type(valid_record(name)) is NormalisedEvent


@pytest.mark.parametrize(
    ("name", "path"),
    [pytest.param(name, path, id=name) for name, path in INVALID_FIXTURES.items()],
)
def test_invalid_fixture_is_rejected(name: str, path: FieldPath) -> None:
    assert_json_rejected(fixture_text(INVALID, name), path)


@pytest.mark.parametrize("name", VALID_FIXTURES)
def test_written_record_equals_fixture(name: str) -> None:
    assert written(valid_record(name)) == valid_data(name)


# EV4, EV5, EV6, EV7: keys, nulls and unknown fields


@pytest.mark.parametrize(("name", "path"), MISSING_KEYS)
def test_missing_key_is_rejected(name: str, path: FieldPath) -> None:
    assert_json_rejected(removed(name, path), path)


@pytest.mark.parametrize(("name", "path"), NULL_ACCEPTED)
def test_nullable_field_accepts_null(name: str, path: FieldPath) -> None:
    record = validate_json_record(NormalisedEvent, changed(name, path, None))
    assert parent_of(written(record), path)[path[-1]] is None


@pytest.mark.parametrize(("name", "path"), NULL_REJECTED)
def test_non_nullable_field_rejects_null(name: str, path: FieldPath) -> None:
    assert_json_rejected(changed(name, path, None), path)


@pytest.mark.parametrize(("name", "path"), OBJECTS)
def test_unknown_key_is_rejected(name: str, path: FieldPath) -> None:
    key_path = (*path, "unexpected")
    assert_json_rejected(changed(name, key_path, 1), key_path)


# EV8, EV9, EV10, EV11: values


@pytest.mark.parametrize("version", ["1.1", "1", 1.0])
def test_unknown_schema_version_is_rejected(version: object) -> None:
    assert_json_rejected(
        changed(SECTION31, ("schema_version",), version), ("schema_version",)
    )


@pytest.mark.parametrize("field", ["run_id", "event_id", "config_hash"])
def test_empty_id_is_rejected(field: str) -> None:
    assert_json_rejected(changed(SECTION31, (field,), ""), (field,))


@pytest.mark.parametrize("label", ["ms", "s", "min", "unknown"])
def test_precision_label_is_accepted(label: str) -> None:
    text = changed(SECTION31, ("ts_precision",), label)
    assert validate_json_record(NormalisedEvent, text).ts_precision == label


@pytest.mark.parametrize("label", ["us", "MS", ""])
def test_unknown_precision_label_is_rejected(label: str) -> None:
    assert_json_rejected(
        changed(SECTION31, ("ts_precision",), label), ("ts_precision",)
    )


@pytest.mark.parametrize(("name", "path", "value"), WRONG_TYPES)
def test_wrong_type_is_rejected(name: str, path: FieldPath, value: object) -> None:
    assert_json_rejected(changed(name, path, value), path)


# EV12: timestamps


@pytest.mark.parametrize(("name", "path", "text", "expected"), PLUS_ZERO)
def test_plus_zero_offset_is_written_as_z(
    name: str, path: FieldPath, text: str, expected: str
) -> None:
    record = validate_json_record(NormalisedEvent, changed(name, path, text))
    assert parent_of(written(record), path)[path[-1]] == expected


@pytest.mark.parametrize(("name", "path", "text"), TIMESTAMP_REJECTED)
def test_timestamp_text_form_is_rejected(name: str, path: FieldPath, text: str) -> None:
    assert_json_rejected(changed(name, path, text), path)


# EV13, EV13b: the process key rule


def test_null_guid_with_pid_and_start_is_accepted() -> None:
    process = valid_record(FALLBACK).process
    assert process is not None
    assert process.guid is None
    assert process.pid == 4120
    assert process.start == datetime(2026, 10, 5, 10, 5, 41, 212345, tzinfo=UTC)


def test_guid_with_null_pid_and_start_is_accepted() -> None:
    process = valid_record(SECTION31).process
    assert process is not None
    assert process.guid == "{...}"
    assert process.pid is None
    assert process.start is None


@pytest.mark.parametrize("field", ["pid", "start"])
def test_null_guid_without_fallback_key_is_rejected(field: str) -> None:
    assert_json_rejected(changed(FALLBACK, ("process", field), None), ("process",))


def test_blank_guid_is_accepted() -> None:
    text = changed(SECTION31, ("process", "guid"), "")
    process = validate_json_record(NormalisedEvent, text).process
    assert process is not None
    assert process.guid == ""


# EV14, EV15: values kept unchanged


def test_original_timestamp_text_is_kept() -> None:
    original = "2026-10-05 14:05:41.212 +04:00"
    text = changed(SECTION31, ("ts_original",), original)
    record = validate_json_record(NormalisedEvent, text)
    assert written(record)["ts_original"] == original


@pytest.mark.parametrize("raw", RAW_VALUES)
def test_raw_is_kept_in_json(raw: dict[str, object]) -> None:
    record = validate_json_record(NormalisedEvent, changed(SECTION31, ("raw",), raw))
    assert repr(written(record)["raw"]) == repr(raw)


@pytest.mark.parametrize("raw", RAW_VALUES)
def test_raw_is_kept_in_python(raw: dict[str, object]) -> None:
    record = NormalisedEvent.model_validate(
        python_input(valid_record(SECTION31), raw=raw)
    )
    assert repr(record.model_dump()["raw"]) == repr(raw)


# EV16, EV16b and the Python-mode control


@pytest.mark.parametrize("name", VALID_FIXTURES)
def test_valid_fixture_is_accepted_as_python_input(name: str) -> None:
    record = valid_record(name)
    assert NormalisedEvent.model_validate(python_input(record)) == record


def test_python_built_record_writes_canonical_timestamps() -> None:
    process = Process(
        guid=None,
        pid=4120,
        start=datetime(2026, 10, 5, 10, 5, 41, 212345, tzinfo=UTC),
        name="cmd.exe",
        executable=None,
        command_line=None,
        parent_guid=None,
    )
    record = NormalisedEvent.model_validate(
        python_input(
            valid_record(SECTION31),
            ts_utc=datetime(2026, 10, 5, 10, 2, 11, 450000, tzinfo=UTC),
            process=process,
        )
    )
    output = written(record)
    assert output["ts_utc"] == "2026-10-05T10:02:11.450Z"
    assert output["process"]["start"] == "2026-10-05T10:05:41.212345Z"


@pytest.mark.parametrize("name", VALID_FIXTURES)
def test_python_mode_round_trip_keeps_record(name: str) -> None:
    record = valid_record(name)
    assert NormalisedEvent.model_validate(record.model_dump()) == record


# EV18: repeated keys


@pytest.mark.parametrize(("anchor", "insert"), DUPLICATES)
def test_repeated_key_is_rejected(anchor: str, insert: str) -> None:
    text = inserted_before(SECTION31, anchor, insert)
    with pytest.raises(DuplicateKeyError):
        validate_json_record(NormalisedEvent, text)


# EV19, EV20: open-object rules on raw


def test_non_finite_raw_is_rejected_in_json() -> None:
    text = changed(SECTION31, ("raw",), {"v": math.nan})
    assert_json_rejected(text, ("raw",))


def test_non_finite_raw_is_rejected_in_python() -> None:
    with pytest.raises(ValidationError) as excinfo:
        NormalisedEvent.model_validate(
            python_input(valid_record(SECTION31), raw={"v": math.inf})
        )
    assert_rejected_at(excinfo, ("raw",))


def test_non_json_raw_value_is_rejected_in_python() -> None:
    raw = {"v": datetime(2026, 10, 5, 10, 2, 11, tzinfo=UTC)}
    with pytest.raises(ValidationError) as excinfo:
        NormalisedEvent.model_validate(python_input(valid_record(SECTION31), raw=raw))
    assert_rejected_at(excinfo, ("raw",))
