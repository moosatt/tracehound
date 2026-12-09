"""Tests for the scenario record (ADR-0013, schema version 1.0).

Phase 0 scenario fixtures are JSON with the structure of the section 21 YAML
example (ADR-0013 section 3). Fixtures are read through validate_json_record
(ADR-0018 section V). Rejection cases start from the valid fixture with one
change; the unchanged fixture is their control. Each error must be located at
the field under test.
"""

import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from tracehound.models.conventions import validate_json_record
from tracehound.models.scenario import Scenario

FIXTURES = Path(__file__).parent.parent / "fixtures" / "scenario"
VALID = FIXTURES / "valid"
INVALID = FIXTURES / "invalid"

BASELINE = "section21_s1.json"
VALID_FIXTURES = [BASELINE]

Path_ = tuple[str | int, ...]

# Each invalid fixture and where its error must be located.
INVALID_FIXTURES: dict[str, Path_] = {
    # ADR-0018 Consequences: the probe's wrong-type boolean inputs.
    "expected_detection_yes.json": ("steps", 0, "expected_detection"),
    "expected_detection_string_one.json": ("steps", 0, "expected_detection"),
    "expected_detection_integer.json": ("steps", 0, "expected_detection"),
    # ADR-0013: atomic or caldera only, for every step.
    "runner_unknown.json": ("steps", 0, "runner"),
    # ADR-0013: at least one variant.
    "variants_empty.json": ("variants",),
    # ADR-0016 section 4: a scenario is not part of a run.
    "run_id_present.json": ("run_id",),
}

# The fields of ADR-0013 section 4, in table order.
SCENARIO_FIELDS = [
    "schema_version",
    "scenario",
    "objective",
    "attck_version",
    "prerequisites",
    "steps",
    "variants",
    "cleanup",
]

STEP_FIELDS = [
    "id",
    "technique",
    "runner",
    "ref",
    "host",
    "expected_evidence",
    "expected_detection",
]


def path_id(path: Path_) -> str:
    """A readable test ID for a field path."""
    return ".".join(str(key) for key in path)


ALL_KEYS = [
    pytest.param(path, id=path_id(path))
    for path in [(field,) for field in SCENARIO_FIELDS]
    + [("steps", 0, field) for field in STEP_FIELDS]
]

# Non-empty strings (ADR-0016 section 4 for the step id; ADR-0013 step table).
NON_EMPTY = [
    pytest.param(path, id=path_id(path))
    for path in [
        ("steps", 0, "id"),
        ("steps", 0, "technique"),
        ("steps", 0, "ref"),
        ("steps", 0, "host"),
    ]
]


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


def read(text: str) -> Scenario:
    """Read a scenario through the record reader."""
    return validate_json_record(Scenario, text)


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
    scenario = read(fixture_text(VALID, BASELINE))
    assert scenario.scenario == "S1-cred-access-to-lateral"
    assert [step.id for step in scenario.steps] == ["step-1", "step-2"]
    assert scenario.steps[1].host == "WS01 -> SRV01"


@pytest.mark.parametrize(
    ("name", "path"),
    [pytest.param(name, path, id=name) for name, path in INVALID_FIXTURES.items()],
)
def test_invalid_fixture_is_rejected(name: str, path: Path_) -> None:
    assert_json_rejected(fixture_text(INVALID, name), path)


def test_written_record_equals_fixture() -> None:
    scenario = read(fixture_text(VALID, BASELINE))
    assert json.loads(scenario.model_dump_json()) == baseline_data()


@pytest.mark.parametrize("path", ALL_KEYS)
def test_missing_key_is_rejected(path: Path_) -> None:
    assert_json_rejected(removed(path), path)


@pytest.mark.parametrize("path", ALL_KEYS)
def test_null_is_rejected(path: Path_) -> None:
    assert_json_rejected(changed(path, None), path)


@pytest.mark.parametrize(
    "path", [pytest.param((), id="top-level"), pytest.param(("steps", 0), id="step")]
)
def test_unknown_key_is_rejected(path: Path_) -> None:
    key_path = (*path, "unexpected")
    assert_json_rejected(changed(key_path, 1), key_path)


def test_config_hash_is_rejected() -> None:
    # ADR-0016 section 6: the scenario file carries no configuration hash.
    assert_json_rejected(changed(("config_hash",), "x"), ("config_hash",))


@pytest.mark.parametrize("version", ["1.1", "1", 1.0])
def test_unknown_schema_version_is_rejected(version: object) -> None:
    assert_json_rejected(changed(("schema_version",), version), ("schema_version",))


@pytest.mark.parametrize("path", NON_EMPTY)
def test_empty_string_is_rejected(path: Path_) -> None:
    assert_json_rejected(changed(path, ""), path)


def test_empty_steps_are_rejected() -> None:
    assert_json_rejected(changed(("steps",), []), ("steps",))


@pytest.mark.parametrize("runner", ["atomic", "caldera"])
def test_runner_is_accepted(runner: str) -> None:
    assert read(changed(("steps", 0, "runner"), runner)).steps[0].runner == runner


@pytest.mark.parametrize("runner", ["manual", "Atomic", ""])
def test_unknown_runner_is_rejected(runner: str) -> None:
    path: Path_ = ("steps", 0, "runner")
    assert_json_rejected(changed(path, runner), path)


@pytest.mark.parametrize(
    "path",
    [
        pytest.param(("prerequisites",), id="prerequisites"),
        pytest.param(("steps", 0, "expected_evidence"), id="expected_evidence"),
    ],
)
def test_list_without_minimum_may_be_empty(path: Path_) -> None:
    written = json.loads(read(changed(path, [])).model_dump_json())
    assert parent_of(written, path)[path[-1]] == []
