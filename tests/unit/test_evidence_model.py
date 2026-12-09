"""Tests for the evidence record (ADR-0010, schema version 1.0).

Fixtures are read through validate_json_record (ADR-0018 section V).
Rejection cases start from the valid fixture with one change; the unchanged
fixture is their control. Each error must be located at the field under test.
"""

import json
import math
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from tracehound.models.conventions import validate_json_record
from tracehound.models.evidence import Evidence

FIXTURES = Path(__file__).parent.parent / "fixtures" / "evidence"
VALID = FIXTURES / "valid"
INVALID = FIXTURES / "invalid"

BASELINE = "section31_memory_process.json"
VALID_FIXTURES = [BASELINE]

FieldPath = tuple[str, ...]
ErrorPath = tuple[str | int, ...]

# Each invalid fixture and where its error must be located.
INVALID_FIXTURES: dict[str, FieldPath] = {
    # ADR-0010 E1: at least one finding ID.
    "finding_ids_empty.json": ("finding_ids",),
    # ADR-0010 table 3.1: no repeats.
    "finding_ids_repeated.json": ("finding_ids",),
    # Section 16: confirms, contradicts or context.
    "relation_unknown.json": ("relation",),
    # ADR-0010 section 3.3: 64 lowercase hexadecimal characters; the section 31
    # example's placeholder is not a hash.
    "sha256_placeholder.json": ("source_artifact", "sha256"),
}

# The fields of ADR-0010 table 3.1, in table order.
TOP_LEVEL_FIELDS = [
    "run_id",
    "schema_version",
    "config_hash",
    "evidence_id",
    "type",
    "host",
    "source_artifact",
    "location",
    "values",
    "finding_ids",
    "relation",
]

SOURCE_FIELDS = ["file", "sha256"]

ALL_KEYS = [pytest.param((field,), id=field) for field in TOP_LEVEL_FIELDS] + [
    pytest.param(("source_artifact", field), id=f"source_artifact.{field}")
    for field in SOURCE_FIELDS
]

# Fields that must be non-empty strings (ADR-0016 sections 4 and 6; ADR-0010).
NON_EMPTY = [
    pytest.param(("run_id",), id="run_id"),
    pytest.param(("config_hash",), id="config_hash"),
    pytest.param(("evidence_id",), id="evidence_id"),
    pytest.param(("type",), id="type"),
    pytest.param(("location",), id="location"),
]

SHA256_REJECTED = [
    pytest.param("0123456789ABCDEF" * 4, id="uppercase"),
    pytest.param("0123456789abcdef" * 4 + "0", id="65-characters"),
    pytest.param(("0123456789abcdef" * 4)[:63], id="63-characters"),
    pytest.param("g" + ("0123456789abcdef" * 4)[1:], id="not-hexadecimal"),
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


def read(text: str) -> Evidence:
    """Read an evidence record through the record reader."""
    return validate_json_record(Evidence, text)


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
    evidence = read(fixture_text(VALID, BASELINE))
    assert evidence.evidence_id == "evd-0012"
    assert evidence.finding_ids == ["f-0001"]


@pytest.mark.parametrize(
    ("name", "path"),
    [pytest.param(name, path, id=name) for name, path in INVALID_FIXTURES.items()],
)
def test_invalid_fixture_is_rejected(name: str, path: FieldPath) -> None:
    assert_json_rejected(fixture_text(INVALID, name), path)


def test_written_record_equals_fixture() -> None:
    evidence = read(fixture_text(VALID, BASELINE))
    assert json.loads(evidence.model_dump_json()) == baseline_data()


@pytest.mark.parametrize("path", ALL_KEYS)
def test_missing_key_is_rejected(path: FieldPath) -> None:
    assert_json_rejected(removed(path), path)


@pytest.mark.parametrize("path", ALL_KEYS)
def test_null_is_rejected(path: FieldPath) -> None:
    assert_json_rejected(changed(path, None), path)


@pytest.mark.parametrize(
    "path",
    [
        pytest.param((), id="top-level"),
        pytest.param(("source_artifact",), id="source_artifact"),
    ],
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


def test_empty_finding_id_entry_is_rejected() -> None:
    assert_json_rejected(changed(("finding_ids",), ["f-0001", ""]), ("finding_ids", 1))


def test_several_distinct_finding_ids_are_accepted() -> None:
    evidence = read(changed(("finding_ids",), ["f-0001", "f-0002"]))
    assert evidence.finding_ids == ["f-0001", "f-0002"]


@pytest.mark.parametrize("relation", ["confirms", "contradicts", "context"])
def test_relation_is_accepted(relation: str) -> None:
    assert read(changed(("relation",), relation)).relation == relation


@pytest.mark.parametrize("relation", ["supports", "Confirms", ""])
def test_unknown_relation_is_rejected(relation: str) -> None:
    assert_json_rejected(changed(("relation",), relation), ("relation",))


@pytest.mark.parametrize("sha256", SHA256_REJECTED)
def test_malformed_sha256_is_rejected(sha256: str) -> None:
    path = ("source_artifact", "sha256")
    assert_json_rejected(changed(path, sha256), path)


def test_non_finite_value_is_rejected() -> None:
    assert_json_rejected(changed(("values",), {"v": math.nan}), ("values",))
