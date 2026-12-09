"""The finding record, schema version 1.0 (ADR-0014; severity values ADR-0008)."""

from typing import Annotated, Literal

from pydantic import Field

from tracehound.models.conventions import NonEmptyStr, RecordModel

# ADR-0008: the ordered severity values, shared with the incident.
Severity = Literal["low", "medium", "high"]

# Section 13: confidence, shared with the incident (ADR-0015 I1).
Confidence = Literal["low", "medium", "high"]


class FindingEntities(RecordModel):
    """The entities a finding concerns; user and process_guid may be null."""

    host: NonEmptyStr
    user: str | None
    process_guid: str | None


class Finding(RecordModel):
    """One claim that cites the exact events behind it, schema version 1.0.

    Record files are read through validate_json_record, which rejects repeated
    keys.
    """

    run_id: NonEmptyStr
    schema_version: Literal["1.0"]
    config_hash: NonEmptyStr
    finding_id: NonEmptyStr
    detection_id: NonEmptyStr
    technique: NonEmptyStr
    severity: Severity
    confidence: Confidence
    confidence_basis: NonEmptyStr
    entities: FindingEntities
    event_ids: Annotated[list[NonEmptyStr], Field(min_length=1)]
    rationale: str
