"""Generate the JSON Schema files in docs/schemas/ from the record models.

The files are never edited by hand (D4; ADR-0018). The same pure function feeds
the writer and the sync tests (G3). Regenerate from the repository root with:

    uv run --locked python -m tracehound.models.generate_schemas
"""

import json
from pathlib import Path

from tracehound.models.conventions import RecordModel
from tracehound.models.event import NormalisedEvent
from tracehound.models.evidence import Evidence
from tracehound.models.finding import Finding
from tracehound.models.incident import Incident
from tracehound.models.scenario import Scenario

REGENERATE_COMMAND = "uv run --locked python -m tracehound.models.generate_schemas"

# G5: the dialect Pydantic generates, stated as the first key of every file.
SCHEMA_DIALECT = "https://json-schema.org/draft/2020-12/schema"

# G1: one file per record model.
RECORD_MODELS: dict[str, type[RecordModel]] = {
    "event.schema.json": NormalisedEvent,
    "finding.schema.json": Finding,
    "evidence.schema.json": Evidence,
    "incident.schema.json": Incident,
    "scenario.schema.json": Scenario,
}

# B5: relative to the repository root, where the command is run.
SCHEMA_DIRECTORY = Path("docs") / "schemas"


def schema_bytes(model: type[RecordModel]) -> bytes:
    """One schema file: validation mode, $schema first, Pydantic's order (G2, G4)."""
    schema = {"$schema": SCHEMA_DIALECT, **model.model_json_schema(mode="validation")}
    text = json.dumps(schema, indent=2, ensure_ascii=False) + "\n"
    return text.encode("utf-8")


def generate_schema_files() -> dict[str, bytes]:
    """Every schema file's name and exact contents."""
    return {name: schema_bytes(model) for name, model in RECORD_MODELS.items()}


def main() -> None:
    """Write every schema file. Never deletes files; the sync test reports extras."""
    SCHEMA_DIRECTORY.mkdir(exist_ok=True)
    for name, content in generate_schema_files().items():
        (SCHEMA_DIRECTORY / name).write_bytes(content)


if __name__ == "__main__":
    main()
