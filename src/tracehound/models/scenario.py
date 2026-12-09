"""The scenario record, schema version 1.0 (ADR-0013)."""

from typing import Annotated, Literal

from pydantic import Field

from tracehound.models.conventions import NonEmptyStr, RecordModel


class ScenarioStep(RecordModel):
    """One step; host is one host or SOURCE -> TARGET, checked only as non-empty."""

    id: NonEmptyStr
    technique: NonEmptyStr
    runner: Literal["atomic", "caldera"]
    ref: NonEmptyStr
    host: NonEmptyStr
    expected_evidence: list[str]
    expected_detection: bool


class Scenario(RecordModel):
    """One emulation scenario, with expectations written before the run, version 1.0.

    Scenario files are read through validate_json_record, which rejects repeated
    keys. A scenario is not part of a run, so it has no run_id or config_hash.
    """

    schema_version: Literal["1.0"]
    scenario: str
    objective: str
    attck_version: str
    prerequisites: list[str]
    steps: Annotated[list[ScenarioStep], Field(min_length=1)]
    variants: Annotated[list[str], Field(min_length=1)]
    cleanup: str
