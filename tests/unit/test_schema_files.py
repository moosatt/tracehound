"""Tests for the generated JSON Schema files in docs/schemas/ (ADR-0018).

The files are generated from the record models and never edited by hand (D4).
These tests regenerate every schema in memory and compare it with the files;
they never write files (G7).
"""

import codecs
import json
from pathlib import Path
from typing import Any

import pytest
from pydantic.json_schema import JsonSchemaMode

from tracehound.models.conventions import RecordModel
from tracehound.models.generate_schemas import (
    RECORD_MODELS,
    REGENERATE_COMMAND,
    generate_schema_files,
)

SCHEMAS = Path(__file__).resolve().parents[2] / "docs" / "schemas"

# G5: the dialect, written first in every file.
FIRST_LINES = b'{\n  "$schema": "https://json-schema.org/draft/2020-12/schema",\n'

# The accepted timestamp text form, copied from ADR-0018 section V.
ADR_PATTERN = (
    r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"\.([0-9]{3}|[0-9]{6})(Z|\+00:00)$"
)

# The nested models of the event schema, and Pydantic's JsonValue (ADR-0018
# G6; recorded Q5 decision).
EVENT_DEFS = [
    "EventInfo",
    "File",
    "JsonValue",
    "Logon",
    "Network",
    "Process",
    "RawRef",
    "Registry",
    "TargetProcess",
    "User",
]

CR = bytes([13])

GENERATED = generate_schema_files()


def event_schema() -> dict[str, Any]:
    """The generated event schema, parsed."""
    schema: dict[str, Any] = json.loads(GENERATED["event.schema.json"])
    return schema


def object_schemas(schema: dict[str, Any]) -> list[dict[str, Any]]:
    """The schema itself and every schema under its $defs."""
    return [schema, *schema.get("$defs", {}).values()]


# S1, S2: the files in docs/schemas/ match the generator (G7)


@pytest.mark.parametrize("name", sorted(GENERATED))
def test_schema_file_matches_models(name: str) -> None:
    path = SCHEMAS / name
    message = f"{path} differs from the models; regenerate with: {REGENERATE_COMMAND}"
    assert path.is_file(), message
    assert path.read_bytes() == GENERATED[name], message


def test_schema_directory_holds_only_generated_files() -> None:
    on_disk = {
        path.relative_to(SCHEMAS).as_posix()
        for path in SCHEMAS.rglob("*")
        if path.is_file()
    }
    assert on_disk == set(GENERATED), f"regenerate with: {REGENERATE_COMMAND}"


# S3: validation and serialization mode give the same schema (G2)


@pytest.mark.parametrize(
    "model", [pytest.param(model, id=name) for name, model in RECORD_MODELS.items()]
)
def test_schema_is_identical_in_both_modes(model: type[RecordModel]) -> None:
    modes: list[JsonSchemaMode] = ["validation", "serialization"]
    validation, serialization = (model.model_json_schema(mode=mode) for mode in modes)
    assert validation == serialization


# S4: output format (G4, G5)


@pytest.mark.parametrize("name", sorted(GENERATED))
def test_schema_file_format(name: str) -> None:
    content = GENERATED[name]
    assert content.startswith(FIRST_LINES)
    assert not content.startswith(codecs.BOM_UTF8)
    assert CR not in content
    assert content.endswith(b"}\n")
    assert not content.endswith(b"\n\n")
    assert b'"$id"' not in content


# S5: closed objects with every key required (ADR-0016 C1, K1)


@pytest.mark.parametrize("name", sorted(GENERATED))
def test_every_object_is_closed_and_fully_required(name: str) -> None:
    schema: dict[str, Any] = json.loads(GENERATED[name])
    checked = 0
    for candidate in object_schemas(schema):
        if "properties" in candidate:
            assert candidate["additionalProperties"] is False
            assert candidate["required"] == list(candidate["properties"])
            checked += 1
    assert checked > 0


# S6: timestamps publish format and pattern (ADR-0018 section V)


def test_event_timestamps_publish_format_and_pattern() -> None:
    schema = event_schema()
    ts_utc = schema["properties"]["ts_utc"]
    start_options = schema["$defs"]["Process"]["properties"]["start"]["anyOf"]
    timestamp_options = [
        option for option in start_options if option.get("type") == "string"
    ]
    assert len(timestamp_options) == 1
    for timestamp in (ts_utc, timestamp_options[0]):
        assert timestamp["format"] == "date-time"
        assert timestamp["pattern"] == ADR_PATTERN


# S7: the nested models of the event schema


def test_event_schema_defs() -> None:
    assert sorted(event_schema()["$defs"]) == EVENT_DEFS
