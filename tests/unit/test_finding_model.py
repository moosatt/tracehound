"""Tests for the finding record (ADR-0014, schema version 1.0; ADR-0008).

Fixtures are read through validate_json_record (ADR-0018 section V).
Rejection cases start from the valid fixture with one change; the unchanged
fixture is their control. Each error must be located at the field under test.
"""

import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from tracehound.models.conventions import validate_json_record
from tracehound.models.finding import Finding

FIXTURES = Path(__file__).parent.parent / "fixtures" / "finding"
VALID = FIXTURES / "valid"
INVALID = FIXTURES / "invalid"

BASELINE = "section31_finding.json"
VALID_FIXTURES = [BASELINE]

FieldPath = tuple[str, ...]
ErrorPath = tuple[str | int, ...]

# Each invalid fixture and where its error must be located.
INVALID_FIXTURES: dict[str, FieldPath] = {
    # ADR-0014 F3: evidence_ids, shown in the section 31 example, is left out.
    "section31_evidence_ids.json": ("evidence_ids",),
    # Section 13: no event reference means no finding.
    "event_ids_empty.json": ("event_ids",),
    # ADR-0008: there is no critical level.
    "severity_critical.json": ("severity",),
}

# The fields of ADR-0014, in table order.
TOP_LEVEL_FIELDS = [
    "run_id",
    "schema_version",
    "config_hash",
    "finding_id",
    "detection_id",
    "technique",
    "severity",
    "confidence",
    "confidence_basis",
    "entities",
    "event_ids",
    "rationale",
]

ENTITY_FIELDS = ["host", "user", "process_guid"]

MISSING_KEYS = [pytest.param((field,), id=field) for field in TOP_LEVEL_FIELDS] + [
    pytest.param(("entities", field), id=f"entities.{field}") for field in ENTITY_FIELDS
]

NULL_ACCEPTED = [
    pytest.param(("entities", "user"), id="entities.user"),
    pytest.param(("entities", "process_guid"), id="entities.process_guid"),
]

NULL_REJECTED = [pytest.param((field,), id=field) for field in TOP_LEVEL_FIELDS] + [
    pytest.param(("entities", "host"), id="entities.host")
]

# Fields that must be non-empty strings (ADR-0016 section 4 and section 6;
# ADR-0014 table and FindingEntities).
NON_EMPTY = [
    pytest.param(("run_id",), id="run_id"),
    pytest.param(("config_hash",), id="config_hash"),
    pytest.param(("finding_id",), id="finding_id"),
    pytest.param(("detection_id",), id="detection_id"),
    pytest.param(("technique",), id="technique"),
    pytest.param(("confidence_basis",), id="confidence_basis"),
    pytest.param(("entities", "host"), id="entities.host"),
]


def fixture_text(directory: Path, name: str) -> str:
    """A fixture's exact text: its bytes decoded as UTF-8, newlines unchanged."""
    return (directory / name).read_bytes().decode("utf-8")


def baseline_data() -> dict[str, Any]:
    """The valid fixture parsed into plain JSON data; a fresh copy each call."""
    data: dict[str, Any] = json.loads(fixture_text(VALID, BASELINE))
    return data


def parent_of(data: dict[str, Any], path: FieldPath) -> dict[str, Any]:
    """The object that holds the last key of path."""
    parent = data
    for key in path[:-1]:
        parent = parent[key]
    return parent


def changed(path: FieldPath, value: object) -> str:
    """The valid fixture as JSON text, with the value at path set to value."""
    data = baseline_data()
    parent_of(data, path)[path[-1]] = value
    return json.dumps(data)


def removed(path: FieldPath) -> str:
    """The valid fixture as JSON text, with the key at path removed."""
    data = baseline_data()
    del parent_of(data, path)[path[-1]]
    return json.dumps(data)


def read(text: str) -> Finding:
    """Read a finding through the record reader."""
    return validate_json_record(Finding, text)


def assert_json_rejected(text: str, path: ErrorPath) -> None:
    """Reading the text raises ValidationError, every error located at path."""
    with pytest.raises(ValidationError) as excinfo:
        read(text)
    errors = excinfo.value.errors()
    assert errors
    for error in errors:
        assert error["loc"][0] == path[0]
        assert error["loc"][: len(path)] == path


def test_every_valid_fixture_is_tested() -> None:
    assert sorted(path.name for path in VALID.iterdir()) == sorted(VALID_FIXTURES)


def test_every_invalid_fixture_is_tested() -> None:
    assert sorted(path.name for path in INVALID.iterdir()) == sorted(INVALID_FIXTURES)


def test_valid_fixture_is_accepted() -> None:
    finding = read(fixture_text(VALID, BASELINE))
    assert finding.finding_id == "f-0001"
    assert finding.event_ids == ["ev-9a31"]


@pytest.mark.parametrize(
    ("name", "path"),
    [pytest.param(name, path, id=name) for name, path in INVALID_FIXTURES.items()],
)
def test_invalid_fixture_is_rejected(name: str, path: FieldPath) -> None:
    assert_json_rejected(fixture_text(INVALID, name), path)


def test_written_record_equals_fixture() -> None:
    finding = read(fixture_text(VALID, BASELINE))
    assert json.loads(finding.model_dump_json()) == baseline_data()


@pytest.mark.parametrize("path", MISSING_KEYS)
def test_missing_key_is_rejected(path: FieldPath) -> None:
    assert_json_rejected(removed(path), path)


@pytest.mark.parametrize("path", NULL_ACCEPTED)
def test_nullable_field_accepts_null(path: FieldPath) -> None:
    written = json.loads(read(changed(path, None)).model_dump_json())
    assert parent_of(written, path)[path[-1]] is None


@pytest.mark.parametrize("path", NULL_REJECTED)
def test_non_nullable_field_rejects_null(path: FieldPath) -> None:
    assert_json_rejected(changed(path, None), path)


@pytest.mark.parametrize(
    "path",
    [pytest.param((), id="top-level"), pytest.param(("entities",), id="entities")],
)
def test_unknown_key_is_rejected(path: FieldPath) -> None:
    key_path = (*path, "unexpected")
    assert_json_rejected(changed(key_path, 1), key_path)


@pytest.mark.parametrize("version", ["1.1", "1", 1.0])
def test_unknown_schema_version_is_rejected(version: object) -> None:
    assert_json_rejected(changed(("schema_version",), version), ("schema_version",))


@pytest.mark.parametrize("path", NON_EMPTY)
def test_empty_string_is_rejected(path: FieldPath) -> None:
    assert_json_rejected(changed(path, ""), path)


def test_empty_event_id_entry_is_rejected() -> None:
    assert_json_rejected(changed(("event_ids",), ["ev-9a31", ""]), ("event_ids", 1))


@pytest.mark.parametrize("field", ["severity", "confidence"])
@pytest.mark.parametrize("level", ["low", "medium", "high"])
def test_level_is_accepted(field: str, level: str) -> None:
    assert getattr(read(changed((field,), level)), field) == level


@pytest.mark.parametrize("field", ["severity", "confidence"])
@pytest.mark.parametrize("level", ["critical", "High", ""])
def test_unknown_level_is_rejected(field: str, level: str) -> None:
    assert_json_rejected(changed((field,), level), (field,))
