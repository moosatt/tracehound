"""Tests for the incident record (ADR-0015, schema version 1.0; gaps ADR-0011).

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
from tracehound.models.incident import Incident

FIXTURES = Path(__file__).parent.parent / "fixtures" / "incident"
VALID = FIXTURES / "valid"
INVALID = FIXTURES / "invalid"

BASELINE = "credential_access_incident.json"
VALID_FIXTURES = [BASELINE]

Path_ = tuple[str | int, ...]

# Each invalid fixture and where its error must be located.
INVALID_FIXTURES: dict[str, Path_] = {
    # ADR-0015 [Derived] time order.
    "time_end_before_start.json": ("time_end",),
    # ADR-0015 I8: at least one sequence and one finding.
    "sequence_ids_empty.json": ("sequence_ids",),
    "finding_ids_empty.json": ("finding_ids",),
    # Section 19: the six status values.
    "status_unknown.json": ("status",),
    # ADR-0011 I3: an unattached_finding gap lists at least one finding.
    "gap_unattached_without_findings.json": ("gaps", 1),
    # Section 19: ground_truth_match is not part of the incident.
    "ground_truth_match.json": ("ground_truth_match",),
}

# The fields of ADR-0015, in table order.
TOP_LEVEL_FIELDS = [
    "run_id",
    "schema_version",
    "incident_id",
    "title",
    "status",
    "severity",
    "severity_basis",
    "confidence",
    "confidence_basis",
    "time_start",
    "time_end",
    "hosts",
    "users",
    "sequence_ids",
    "finding_ids",
    "evidence_ids",
    "techniques",
    "stages",
    "link_reasons",
    "gaps",
    "analyst_notes",
    "conclusion",
    "provenance",
]

NESTED_FIELDS: list[Path_] = [
    ("hosts", 0, "name"),
    ("hosts", 0, "role"),
    ("users", 0, "name"),
    ("users", 0, "role"),
    ("techniques", 0, "technique_id"),
    ("techniques", 0, "tactic"),
    ("techniques", 0, "attck_version"),
    ("gaps", 0, "category"),
    ("gaps", 0, "detail"),
    ("gaps", 0, "finding_ids"),
    ("provenance", "pipeline_version"),
    ("provenance", "config_hash"),
    ("provenance", "ruleset_version"),
]


def path_id(path: Path_) -> str:
    """A readable test ID for a field path."""
    return ".".join(str(key) for key in path)


TOP_LEVEL_PATHS: list[Path_] = [(field,) for field in TOP_LEVEL_FIELDS]

MISSING_KEYS = [
    pytest.param(path, id=path_id(path)) for path in TOP_LEVEL_PATHS + NESTED_FIELDS
]

# conclusion is the only nullable field; every other value rejects null.
NULL_REJECTED = [
    pytest.param(path, id=path_id(path))
    for path in TOP_LEVEL_PATHS + NESTED_FIELDS
    if path != ("conclusion",)
]

OBJECTS = [
    pytest.param((), id="top-level"),
    pytest.param(("hosts", 0), id="hosts.0"),
    pytest.param(("users", 0), id="users.0"),
    pytest.param(("techniques", 0), id="techniques.0"),
    pytest.param(("gaps", 0), id="gaps.0"),
    pytest.param(("provenance",), id="provenance"),
]

# Non-empty strings (ADR-0016 section 4; ADR-0015 table and sub-models;
# ADR-0011 I3). title and role have no such rule (ADR-0015 open question 5).
NON_EMPTY = [
    pytest.param(path, id=path_id(path))
    for path in [
        ("run_id",),
        ("incident_id",),
        ("severity_basis",),
        ("confidence_basis",),
        ("hosts", 0, "name"),
        ("users", 0, "name"),
        ("techniques", 0, "technique_id"),
        ("techniques", 0, "tactic"),
        ("techniques", 0, "attck_version"),
        ("gaps", 0, "detail"),
        ("provenance", "pipeline_version"),
        ("provenance", "config_hash"),
        ("provenance", "ruleset_version"),
    ]
]

# Lists of IDs whose entries are IDs (ADR-0016 section 4).
ID_LISTS = [
    pytest.param(path, id=path_id(path))
    for path in [
        ("sequence_ids",),
        ("finding_ids",),
        ("evidence_ids",),
        ("gaps", 1, "finding_ids"),
    ]
]

# ADR-0015 I8: these lists can be empty.
MAY_BE_EMPTY = [
    "hosts",
    "users",
    "evidence_ids",
    "techniques",
    "stages",
    "link_reasons",
    "gaps",
    "analyst_notes",
]

STATUSES = ["new", "triaged", "investigating", "confirmed", "false_positive", "closed"]


def fixture_text(directory: Path, name: str) -> str:
    """A fixture's exact text: its bytes decoded as UTF-8, newlines unchanged."""
    return (directory / name).read_bytes().decode("utf-8")


def baseline_data() -> dict[str, Any]:
    """The valid fixture parsed into plain JSON data; a fresh copy each call."""
    data: dict[str, Any] = json.loads(fixture_text(VALID, BASELINE))
    return data


def parent_of(data: Any, path: Path_) -> Any:
    """The object or list that holds the last key of path."""
    parent = data
    for key in path[:-1]:
        parent = parent[key]
    return parent


def changed(path: Path_, value: object) -> str:
    """The valid fixture as JSON text, with the value at path set to value."""
    data = baseline_data()
    parent_of(data, path)[path[-1]] = value
    return json.dumps(data)


def removed(path: Path_) -> str:
    """The valid fixture as JSON text, with the key at path removed."""
    data = baseline_data()
    del parent_of(data, path)[path[-1]]
    return json.dumps(data)


def read(text: str) -> Incident:
    """Read an incident through the record reader."""
    return validate_json_record(Incident, text)


def assert_json_rejected(text: str, path: Path_) -> None:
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
    incident = read(fixture_text(VALID, BASELINE))
    assert incident.incident_id == "inc-0001"
    assert incident.conclusion is None
    assert incident.analyst_notes == []


@pytest.mark.parametrize(
    ("name", "path"),
    [pytest.param(name, path, id=name) for name, path in INVALID_FIXTURES.items()],
)
def test_invalid_fixture_is_rejected(name: str, path: Path_) -> None:
    assert_json_rejected(fixture_text(INVALID, name), path)


def test_written_record_equals_fixture() -> None:
    incident = read(fixture_text(VALID, BASELINE))
    assert json.loads(incident.model_dump_json()) == baseline_data()


@pytest.mark.parametrize("path", MISSING_KEYS)
def test_missing_key_is_rejected(path: Path_) -> None:
    assert_json_rejected(removed(path), path)


@pytest.mark.parametrize("path", NULL_REJECTED)
def test_null_is_rejected(path: Path_) -> None:
    assert_json_rejected(changed(path, None), path)


def test_conclusion_accepts_text() -> None:
    incident = read(changed(("conclusion",), "fixture-conclusion"))
    assert incident.conclusion == "fixture-conclusion"


@pytest.mark.parametrize("path", OBJECTS)
def test_unknown_key_is_rejected(path: Path_) -> None:
    key_path = (*path, "unexpected")
    assert_json_rejected(changed(key_path, 1), key_path)


@pytest.mark.parametrize("version", ["1.1", "1", 1.0])
def test_unknown_schema_version_is_rejected(version: object) -> None:
    assert_json_rejected(changed(("schema_version",), version), ("schema_version",))


@pytest.mark.parametrize("path", NON_EMPTY)
def test_empty_string_is_rejected(path: Path_) -> None:
    assert_json_rejected(changed(path, ""), path)


@pytest.mark.parametrize("path", ID_LISTS)
def test_empty_id_entry_is_rejected(path: Path_) -> None:
    assert_json_rejected(changed(path, ["id-0001", ""]), (*path, 1))


@pytest.mark.parametrize("field", MAY_BE_EMPTY)
def test_list_may_be_empty(field: str) -> None:
    assert getattr(read(changed((field,), [])), field) == []


@pytest.mark.parametrize("status", STATUSES)
def test_status_is_accepted(status: str) -> None:
    assert read(changed(("status",), status)).status == status


@pytest.mark.parametrize("status", ["open", "New", ""])
def test_unknown_status_is_rejected(status: str) -> None:
    assert_json_rejected(changed(("status",), status), ("status",))


@pytest.mark.parametrize("field", ["severity", "confidence"])
@pytest.mark.parametrize("level", ["low", "medium", "high"])
def test_level_is_accepted(field: str, level: str) -> None:
    assert getattr(read(changed((field,), level)), field) == level


@pytest.mark.parametrize("field", ["severity", "confidence"])
@pytest.mark.parametrize("level", ["critical", "High", ""])
def test_unknown_level_is_rejected(field: str, level: str) -> None:
    assert_json_rejected(changed((field,), level), (field,))


@pytest.mark.parametrize("category", ["missing_artefact", "parse_coverage_warning"])
def test_gap_category_without_findings_is_accepted(category: str) -> None:
    incident = read(changed(("gaps", 0, "category"), category))
    assert incident.gaps[0].category == category
    assert incident.gaps[0].finding_ids == []


def test_unknown_gap_category_is_rejected() -> None:
    path: Path_ = ("gaps", 0, "category")
    assert_json_rejected(changed(path, "clock_skew"), path)


def test_equal_start_and_end_are_accepted() -> None:
    incident = read(changed(("time_end",), "2026-10-05T10:02:11.450Z"))
    assert incident.time_end == incident.time_start


@pytest.mark.parametrize("field", ["time_start", "time_end"])
def test_timestamp_text_form_is_rejected(field: str) -> None:
    assert_json_rejected(changed((field,), "1728122531"), (field,))
